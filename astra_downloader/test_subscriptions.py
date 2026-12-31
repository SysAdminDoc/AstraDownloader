"""Tests for scheduled feeds and the archive."""

import ast
import contextlib
import hashlib
import importlib
import inspect
import io
import re
import json
import os
import queue
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
import zipfile
from datetime import datetime, timedelta
from unittest import mock
from pathlib import Path
import xml.etree.ElementTree as ET
import astra_downloader as ad

try:
    from .testing_support import *  # noqa: F401,F403
except ImportError:  # Flat source-path compatibility.
    from testing_support import *  # noqa: F401,F403


class SubscriptionTests(unittest.TestCase):
    def _store(self, path, clock=lambda: 1000.0):
        return ad.SubscriptionStore(
            path=path,
            reader=ad.load_json_file,
            writer=ad.atomic_write_json,
            logger=self.fail,
            normalize_url=ad.normalize_url,
            is_youtube_url=ad.is_youtube_url,
            clean_text=ad.clean_text,
            clamp_int=ad.clamp_int,
            coerce_bool=ad.coerce_bool,
            clock=clock,
        )

    def test_a_scan_persists_once_regardless_of_candidate_count(self):
        # reserve + mark_queued used to fsync the whole document per candidate,
        # on the same lock the Qt main thread and /health take.
        writes = []

        def counting_writer(target, payload):
            writes.append(target)
            return ad.atomic_write_json(target, payload)

        with tempfile.TemporaryDirectory() as tmp:
            store = ad.SubscriptionStore(
                path=Path(tmp) / "batched.json",
                reader=ad.load_json_file,
                writer=counting_writer,
                logger=self.fail,
                normalize_url=ad.normalize_url,
                is_youtube_url=ad.is_youtube_url,
                clean_text=ad.clean_text,
                clamp_int=ad.clamp_int,
                coerce_bool=ad.coerce_bool,
                clock=lambda: 1000.0,
            )
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel", interval_minutes=5, now=1000,
            )
            self.assertIsNone(error)

            candidates = [
                {"id": f"video{index}", "title": f"Video {index}",
                 "url": f"https://www.youtube.com/watch?v=video{index:07d}"}
                for index in range(50)
            ]
            queued_ids = iter(range(1, 1000))
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: (candidates, None),
                enqueue=lambda *_args: (f"dl-{next(queued_ids)}", None),
            )

            writes.clear()
            result = manager.scan_subscription(record["id"], now=2000)

            self.assertEqual(result["queued"], 50)
            self.assertFalse(result["error"])
            # begin_scan, the coalesced candidate loop, and finish_scan. The
            # bound is what matters: it must not grow with the candidate count.
            self.assertLessEqual(
                len(writes), 4,
                f"a 50-candidate scan wrote {len(writes)} times",
            )
            reloaded = json.loads((Path(tmp) / "batched.json").read_text(encoding="utf-8"))
            self.assertEqual(
                sum(1 for entry in reloaded["archive"].values()
                    if entry.get("status") == "queued"),
                50,
                "every claim must survive the coalesced write",
            )

    def test_another_thread_still_writes_while_a_scan_batches(self):
        # A store-wide batch would defer the GUI thread's write and hand it
        # back success, so Add subscription during a scan would report "Added"
        # with nothing on disk.
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "concurrent.json"
            store = self._store(state)
            barrier = threading.Event()
            released = threading.Event()

            def batching():
                with store.batched_saves():
                    store.add_subscription(
                        "https://www.youtube.com/@first", interval_minutes=5, now=1000,
                    )
                    barrier.set()
                    released.wait(5)

            worker = threading.Thread(target=batching)
            worker.start()
            self.addCleanup(worker.join)
            self.assertTrue(barrier.wait(5))

            record, error = store.add_subscription(
                "https://www.youtube.com/@second", interval_minutes=5, now=1000,
            )
            self.assertIsNone(error)
            on_disk = json.loads(state.read_text(encoding="utf-8"))
            self.assertIn(
                "https://www.youtube.com/@second",
                [item["url"] for item in on_disk["subscriptions"]],
                "a write from outside the batch must not be deferred",
            )
            released.set()
            worker.join(5)

    def test_a_reservation_is_on_disk_before_anything_is_enqueued(self):
        # _enqueue reaches the download manager, which persists its own queue
        # and restores it on the next launch. A claim still only in memory when
        # the process dies leaves a restored download with no archive entry, so
        # the next scan queues the same video again.
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "ordering.json"
            store = self._store(state)
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel", interval_minutes=5, now=1000,
            )
            self.assertIsNone(error)

            candidates = [
                {"id": f"video{index}", "title": f"Video {index}",
                 "url": f"https://www.youtube.com/watch?v=video{index:07d}"}
                for index in range(5)
            ]
            reserved_at_first_enqueue = []

            def enqueue(*_args):
                if not reserved_at_first_enqueue:
                    document = json.loads(state.read_text(encoding="utf-8"))
                    reserved_at_first_enqueue.append(len(document["archive"]))
                return "dl-1", None

            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: (candidates, None),
                enqueue=enqueue,
            )
            manager.scan_subscription(record["id"], now=2000)

            self.assertEqual(
                reserved_at_first_enqueue, [5],
                "every claim must be durable before the first download is queued",
            )

    def test_a_scan_that_cannot_persist_reports_it_once(self):
        # Inside a batch each mutation reports success on the strength of the
        # pending write, so the failure has to surface when the batch flushes.
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "unwritable.json")
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel", interval_minutes=5, now=1000,
            )
            self.assertIsNone(error)
            store._logger = lambda _message: None

            def failing_writer(_target, _payload):
                raise OSError("disk full")

            candidates = [
                {"id": f"video{index}", "title": f"Video {index}",
                 "url": f"https://www.youtube.com/watch?v=video{index:07d}"}
                for index in range(5)
            ]
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: (candidates, None),
                enqueue=lambda *_args: ("dl-1", None),
            )
            store._writer = failing_writer
            result = manager.scan_subscription(record["id"], now=2000)

            self.assertIn("Could not save subscriptions", result["error"])

    def test_history_reads_the_archive_without_the_deep_copy(self):
        # archive_entries() deep-copies every record under the store lock; at
        # the 20,000-entry cap the Qt main thread paid a multi-megabyte copy
        # per History refresh. The history path must use the scalar
        # projection instead, and the projection must never call the deep
        # copier.
        subs_mod = subscriptions_module()
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "view.json")
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-view", interval_minutes=60)
            self.assertIsNone(error)
            for index in range(20_000):
                store._data["archive"][f"id:v{index}"] = {
                    "url": f"https://www.youtube.com/watch?v=v{index}",
                    "title": f"Video {index}",
                    "status": "complete",
                    "subscriptionId": record["id"],
                    "completedAt": 1000.0 + index,
                    "nested": {"payload": ["that", "history", "never", "reads"]},
                }
            with mock.patch.object(
                subs_mod, "_copy",
                side_effect=AssertionError("history must not deep-copy the archive"),
            ):
                view = store.archive_history_view()
            self.assertEqual(len(view), 20_000)
            sample = view["id:v0"]
            self.assertEqual(sample["title"], "Video 0")
            self.assertNotIn("nested", sample, "the projection carries scalars only")
            result = ad.query_history_entries(
                [], sort="newest", offset=0, limit=5, archive_entries=view)
            self.assertEqual(result["count"], 5)
            self.assertEqual(result["total"], 20_000)
            self.assertEqual(
                result["history"][0]["title"], "Video 19999",
                "the projection must satisfy sorting on the query path",
            )

    def test_manual_scans_are_capped_by_the_scan_gate_and_none_are_dropped(self):
        # request_scan used to spawn an unbounded thread per subscription, each
        # running yt-dlp; at the 100-record cap "Scan now" down the list could
        # hold 100 concurrent probes. The gate must bound concurrency without
        # dropping any scan.
        subs_mod = subscriptions_module()
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "gate.json", clock=time.time)
            sub_ids = []
            for index in range(8):
                record, error = store.add_subscription(
                    f"https://www.youtube.com/@astra-gate-{index}",
                    interval_minutes=60,
                )
                self.assertIsNone(error)
                sub_ids.append(record["id"])

            active = {"now": 0, "peak": 0}
            probed = []
            gate_lock = threading.Lock()

            def probe(url):
                with gate_lock:
                    active["now"] += 1
                    active["peak"] = max(active["peak"], active["now"])
                    probed.append(url)
                time.sleep(0.05)
                with gate_lock:
                    active["now"] -= 1
                return ([], None)

            manager = ad.SubscriptionManager(
                store=store,
                probe=probe,
                enqueue=lambda *_args: (None, None),
            )
            for sub_id in sub_ids:
                result, error = manager.request_scan(sub_id)
                self.assertIsNone(error)
                self.assertTrue(result["scheduled"])

            deadline = time.time() + 15
            while time.time() < deadline:
                with manager._lock:
                    if not manager._scan_ids:
                        break
                time.sleep(0.02)
            with manager._lock:
                self.assertEqual(manager._scan_ids, set(), "scans must all finish")

            with gate_lock:
                self.assertEqual(active["now"], 0)
                self.assertEqual(
                    len(probed), len(sub_ids), "no requested scan may be dropped"
                )
                self.assertLessEqual(
                    active["peak"], subs_mod.SUBSCRIPTION_SCAN_MAX_CONCURRENT,
                    "concurrent yt-dlp probes must stay under the gate",
                )

    def test_subscription_and_archive_state_round_trip_across_store_instances(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "subscriptions.json"
            store = self._store(path)
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel",
                interval_minutes=1,
                title="Astra channel",
            )
            self.assertIsNone(error)
            self.assertEqual(record["intervalMinutes"], ad.SUBSCRIPTION_MIN_INTERVAL_MINUTES)
            candidate = {
                "id": "video-001",
                "url": "https://www.youtube.com/watch?v=video-001",
                "title": "First upload",
            }
            key = ad.subscription_archive_key(candidate)
            self.assertEqual(store.reserve_archive(key, candidate, record["id"]),
                             subscriptions_module().RESERVE_OK)
            self.assertTrue(store.mark_archive_queued(key, "dl_subscription_1"))
            self.assertEqual(store.mark_download("dl_subscription_1", "complete"), 1)

            restored = self._store(path)
            self.assertEqual(restored.list_subscriptions()[0]["url"], record["url"])
            self.assertEqual(restored.archive_summary()["complete"], 1)
            self.assertEqual(restored.archive_entries()[key]["status"], "complete")

    def test_missing_and_older_subscription_schemas_migrate_on_save(self):
        for stored_version in (None, ad.SUBSCRIPTION_SCHEMA_VERSION - 1):
            with self.subTest(stored_version=stored_version), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "legacy-subscriptions.json"
                payload = {
                    "subscriptions": [{
                        "id": "legacy-subscription",
                        "url": "https://www.youtube.com/@legacy",
                        "enabled": False,
                    }],
                    "archive": {},
                }
                if stored_version is not None:
                    payload["schemaVersion"] = stored_version
                path.write_text(json.dumps(payload), encoding="utf-8")
                logs = []
                store = ad.SubscriptionStore(
                    path=path,
                    reader=ad.load_json_file,
                    writer=ad.atomic_write_json,
                    logger=logs.append,
                )

                self.assertEqual(len(store.list_subscriptions()), 1)
                updated, error = store.update_subscription(
                    "legacy-subscription", title="Migrated"
                )

                self.assertIsNotNone(updated)
                self.assertIsNone(error)
                self.assertEqual(
                    json.loads(path.read_text(encoding="utf-8"))["schemaVersion"],
                    ad.SUBSCRIPTION_SCHEMA_VERSION,
                )
                self.assertTrue(any("Migrating subscription state" in message for message in logs))

    def test_newer_subscription_schema_is_read_only_and_names_the_real_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "future-subscriptions.json"
            future = {
                "schemaVersion": ad.SUBSCRIPTION_SCHEMA_VERSION + 1,
                "futureOnly": {"preserve": True},
                "subscriptions": [],
                "archive": {},
            }
            path.write_text(json.dumps(future), encoding="utf-8")
            store = ad.SubscriptionStore(
                path=path,
                reader=ad.load_json_file,
                writer=ad.atomic_write_json,
                logger=lambda _message: None,
            )

            record, error = store.add_subscription("https://www.youtube.com/@future")
            self.assertIsNone(record)
            self.assertIn("newer, incompatible Astra Downloader version", error)
            self.assertNotIn("disk space", error)
            self.assertEqual(
                store.remove_subscription("future-subscription")[1], error
            )
            self.assertEqual(
                store.reserve_archive(
                    "id:future", {
                        "id": "future", "url": "https://www.youtube.com/watch?v=future"
                    }, "future-subscription"
                ),
                subscriptions_module().RESERVE_SAVE_FAILED,
            )
            manager = subscriptions_module().SubscriptionManager(
                store=store,
                probe=lambda _url: ([], None),
                enqueue=lambda *_args: (None, None),
            )
            result = manager.scan_subscription("future-subscription")
            self.assertIn("newer, incompatible Astra Downloader version", result["error"])
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), future)

    def test_begin_scan_moves_a_due_subscription_to_its_next_interval(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "schedule.json")
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel",
                interval_minutes=5,
                now=1000,
            )
            self.assertIsNone(error)
            self.assertEqual(
                [item["id"] for item in store.due_subscriptions(now=1000)],
                [record["id"]],
            )

            started = store.begin_scan(record["id"], now=1000)

            self.assertEqual(started["lastScanAt"], 1000)
            self.assertEqual(started["nextScanAt"], 1300)
            self.assertEqual(store.due_subscriptions(now=1000), [])
            self.assertEqual(
                [item["id"] for item in store.due_subscriptions(now=1300)],
                [record["id"]],
            )

    def test_due_subscriptions_filters_disabled_and_future_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "due-filter.json")
            due, error = store.add_subscription(
                "https://www.youtube.com/@due-channel", interval_minutes=1,
                now=1000,
            )
            self.assertIsNone(error)
            future, error = store.add_subscription(
                "https://www.youtube.com/@future-channel", interval_minutes=10,
                now=1000,
            )
            self.assertIsNone(error)
            disabled, error = store.add_subscription(
                "https://www.youtube.com/@disabled-channel", interval_minutes=1,
                now=1000,
            )
            self.assertIsNone(error)
            self.assertIsNotNone(store.update_subscription(
                disabled["id"], enabled=False, now=1000
            )[0])
            store.begin_scan(future["id"], now=1000)

            due_ids = [item["id"] for item in store.due_subscriptions(now=1000)]

            self.assertEqual(due_ids, [due["id"]])

    def test_reconcile_reopens_an_interrupted_archive_claim_for_retry(self):
        subs = subscriptions_module()
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "interrupted.json")
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel"
            )
            self.assertIsNone(error)
            candidate = {
                "id": "video-interrupted",
                "url": "https://www.youtube.com/watch?v=video-interrupted",
                "title": "Interrupted upload",
            }
            key = ad.subscription_archive_key(candidate)
            self.assertEqual(
                store.reserve_archive(key, candidate, record["id"], now=1000),
                subs.RESERVE_OK,
            )
            self.assertTrue(store.mark_archive_queued(key, "dl_orphan", now=1000))

            self.assertTrue(store.reconcile_downloads([], now=1001))
            orphan = store.archive_entries()[key]
            self.assertEqual(orphan["status"], "failed")
            self.assertEqual(orphan["downloadId"], "")
            self.assertEqual(orphan["attempts"], 1)
            self.assertIn("interrupted", orphan["lastError"])
            retry_at = 1001 + subs.SUBSCRIPTION_RETRY_BASE_SECONDS
            self.assertEqual(orphan["nextRetryAt"], retry_at)
            self.assertEqual(
                store.reserve_archive(key, candidate, record["id"], now=retry_at),
                subs.RESERVE_OK,
            )

    def test_runtime_archive_trim_keeps_live_claims_at_the_bound(self):
        subs = subscriptions_module()
        with tempfile.TemporaryDirectory() as tmp:
            store = ad.SubscriptionStore(
                path=Path(tmp) / "bounded.json",
                reader=ad.load_json_file,
                writer=ad.atomic_write_json,
                max_archive_entries=2,
            )
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel"
            )
            self.assertIsNone(error)
            candidates = [
                {
                    "id": "video-live",
                    "url": "https://www.youtube.com/watch?v=video-live",
                    "title": "Live claim",
                },
                {
                    "id": "video-complete",
                    "url": "https://www.youtube.com/watch?v=video-complete",
                    "title": "Completed claim",
                },
                {
                    "id": "video-new",
                    "url": "https://www.youtube.com/watch?v=video-new",
                    "title": "New claim",
                },
            ]
            keys = [ad.subscription_archive_key(candidate) for candidate in candidates]
            self.assertEqual(
                store.reserve_archive(keys[0], candidates[0], record["id"], now=1000),
                subs.RESERVE_OK,
            )
            self.assertTrue(store.mark_archive_queued(keys[0], "dl_live", now=1000))
            self.assertEqual(
                store.reserve_archive(keys[1], candidates[1], record["id"], now=1001),
                subs.RESERVE_OK,
            )
            self.assertTrue(store.mark_archive_queued(keys[1], "dl_complete", now=1001))
            self.assertEqual(store.mark_download("dl_complete", "complete", now=1001), 1)
            self.assertEqual(
                store.reserve_archive(keys[2], candidates[2], record["id"], now=1002),
                subs.RESERVE_OK,
            )

            entries = store.archive_entries()
            self.assertEqual(len(entries), 2)
            self.assertEqual(set(entries), {keys[0], keys[2]})
            self.assertEqual(entries[keys[0]]["status"], "queued")

    def test_loading_over_cap_subscriptions_preserves_and_reports_them(self):
        logs = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "over-cap-subscriptions.json"
            records = [
                {
                    "id": f"sub_over_{index}",
                    "url": f"https://www.youtube.com/@over-cap-{index}",
                    "enabled": False,
                }
                for index in range(3)
            ]
            path.write_text(json.dumps({
                "schemaVersion": ad.SUBSCRIPTION_SCHEMA_VERSION,
                "subscriptions": records,
                "archive": {},
            }), encoding="utf-8")
            store = ad.SubscriptionStore(
                path=path,
                reader=ad.load_json_file,
                writer=ad.atomic_write_json,
                logger=logs.append,
                max_records=2,
            )

            self.assertEqual(len(store.list_subscriptions()), 3)
            self.assertTrue(any("preserving" in message for message in logs))
            self.assertIsNotNone(store.update_subscription(
                "sub_over_0", title="Still here"
            )[0])
            persisted = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(len(persisted["subscriptions"]), 3)

    def test_loading_over_cap_archive_preserves_and_reports_entries(self):
        logs = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "over-cap-archive.json"
            archive = {
                f"id:archive-{index}": {
                    "url": f"https://www.youtube.com/watch?v=archive-{index}",
                    "status": "complete",
                    "updatedAt": 1000 + index,
                }
                for index in range(3)
            }
            path.write_text(json.dumps({
                "schemaVersion": ad.SUBSCRIPTION_SCHEMA_VERSION,
                "subscriptions": [],
                "archive": archive,
            }), encoding="utf-8")
            store = ad.SubscriptionStore(
                path=path,
                reader=ad.load_json_file,
                writer=ad.atomic_write_json,
                logger=logs.append,
                max_archive_entries=2,
            )

            self.assertEqual(len(store.archive_entries()), 3)
            self.assertTrue(any("over-limit" in message for message in logs))
            owner, error = store.add_subscription("https://www.youtube.com/@archive-owner")
            self.assertIsNone(error)
            candidate = {
                "id": "archive-new",
                "url": "https://www.youtube.com/watch?v=archive-new",
                "title": "New archive entry",
            }
            self.assertEqual(
                store.reserve_archive(
                    ad.subscription_archive_key(candidate),
                    candidate,
                    owner["id"],
                    now=2000,
                ),
                subscriptions_module().RESERVE_OK,
            )
            persisted = json.loads(path.read_text(encoding="utf-8"))
            self.assertLessEqual(len(persisted["archive"]), 2)
            self.assertTrue(any("removed" in message for message in logs))

    def test_archive_key_migration_keeps_the_highest_priority_collision(self):
        logs = []
        url = "https://www.youtube.com/watch?v=collision-video"
        key = ad.subscription_archive_key({"url": url})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "archive-collision.json"
            path.write_text(json.dumps({
                "schemaVersion": ad.SUBSCRIPTION_SCHEMA_VERSION,
                "subscriptions": [],
                "archive": {
                    "url:legacy-collision": {
                        "url": url,
                        "status": "failed",
                        "updatedAt": 9000,
                    },
                    key: {
                        "url": url,
                        "status": "complete",
                        "updatedAt": 1000,
                    },
                },
            }), encoding="utf-8")
            store = ad.SubscriptionStore(
                path=path,
                reader=ad.load_json_file,
                writer=ad.atomic_write_json,
                logger=logs.append,
            )

            entries = store.archive_entries()
            self.assertEqual(set(entries), {key})
            self.assertEqual(entries[key]["status"], "complete")
            self.assertTrue(any("duplicate" in message for message in logs))

    def test_failed_archive_trim_restores_only_the_changed_entries(self):
        subs = subscriptions_module()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rollback.json"
            writes = {"fail": False}

            def writer(actual_path, data):
                if writes["fail"]:
                    raise OSError("disk full")
                ad.atomic_write_json(actual_path, data)

            store = ad.SubscriptionStore(
                path=path,
                reader=ad.load_json_file,
                writer=writer,
                logger=lambda _message: None,
                max_archive_entries=2,
            )
            record, error = store.add_subscription(
                "https://www.youtube.com/@rollback-channel"
            )
            self.assertIsNone(error)
            candidates = [
                {
                    "id": f"video-rollback-{index}",
                    "url": f"https://www.youtube.com/watch?v=video-rollback-{index}",
                    "title": f"Rollback {index}",
                }
                for index in range(3)
            ]
            for candidate in candidates[:2]:
                self.assertEqual(
                    store.reserve_archive(
                        ad.subscription_archive_key(candidate),
                        candidate,
                        record["id"],
                        now=1000,
                    ),
                    subs.RESERVE_OK,
                )
            before = store.archive_entries()
            saved_file = path.read_text(encoding="utf-8")
            writes["fail"] = True

            result = store.reserve_archive(
                ad.subscription_archive_key(candidates[2]),
                candidates[2],
                record["id"],
                now=1001,
            )

            self.assertEqual(result, subs.RESERVE_SAVE_FAILED)
            self.assertEqual(store.archive_entries(), before)
            self.assertEqual(path.read_text(encoding="utf-8"), saved_file)

    def test_completed_download_updates_only_its_subscription_archive_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "completion.json")
            first, error = store.add_subscription(
                "https://www.youtube.com/@astra-first"
            )
            self.assertIsNone(error)
            second, error = store.add_subscription(
                "https://www.youtube.com/@astra-second"
            )
            self.assertIsNone(error)
            candidates = [
                {
                    "id": "video-first",
                    "url": "https://www.youtube.com/watch?v=video-first",
                    "title": "First subscription upload",
                },
                {
                    "id": "video-second",
                    "url": "https://www.youtube.com/watch?v=video-second",
                    "title": "Second subscription upload",
                },
            ]
            keys = [ad.subscription_archive_key(candidate) for candidate in candidates]
            self.assertEqual(
                store.reserve_archive(keys[0], candidates[0], first["id"], now=1000),
                subscriptions_module().RESERVE_OK,
            )
            self.assertTrue(store.mark_archive_queued(keys[0], "dl_first", now=1000))
            self.assertEqual(
                store.reserve_archive(keys[1], candidates[1], second["id"], now=1000),
                subscriptions_module().RESERVE_OK,
            )
            self.assertTrue(store.mark_archive_queued(keys[1], "dl_second", now=1000))
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: ([], None),
                enqueue=lambda *_args: (None, "not used"),
                status_reader=lambda download_id: (
                    "complete" if download_id == "dl_first" else "failed"
                ),
            )

            self.assertEqual(manager.handle_download_completed("dl_first"), 1)

            entries = store.archive_entries()
            self.assertEqual(entries[keys[0]]["status"], "complete")
            self.assertEqual(entries[keys[0]]["subscriptionId"], first["id"])
            self.assertIsNotNone(entries[keys[0]]["completedAt"])
            self.assertEqual(entries[keys[1]]["status"], "queued")
            self.assertEqual(entries[keys[1]]["subscriptionId"], second["id"])

    def test_a_cancelled_item_stays_skipped_until_it_is_allowed_again(self):
        module = subscriptions_module()
        config_module = importlib.import_module(
            ad.SubscriptionStore.__module__.replace("subscriptions", "config"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cancel.json"
            store = self._store(path)
            record, error = store.add_subscription("https://www.youtube.com/@astra-cancel")
            self.assertIsNone(error)
            statuses = {"dl_running": "cancelled", "dl_pending": "cancelled", "dl_broken": "failed"}
            candidates = [
                {"id": f"video-{name}", "url": f"https://www.youtube.com/watch?v=video-{name}",
                 "title": name}
                for name in ("running", "pending", "broken")
            ]
            keys = [ad.subscription_archive_key(candidate) for candidate in candidates]
            for key, candidate, download_id in zip(keys, candidates, statuses):
                self.assertEqual(store.reserve_archive(key, candidate, record["id"], now=1000),
                                 module.RESERVE_OK)
                self.assertTrue(store.mark_archive_queued(key, download_id, now=1000))
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: ([], None),
                enqueue=lambda *_args: (None, "not used"),
                status_reader=statuses.get,
            )
            for download_id in statuses:
                self.assertEqual(manager.handle_download_completed(download_id), 1)

            reloaded = self._store(path)
            entries = reloaded.archive_entries()
            for key in keys[:2]:
                self.assertEqual(entries[key]["status"], "skipped")
                self.assertIsNone(entries[key]["nextRetryAt"])
                self.assertEqual(entries[key]["lastError"], module.SUBSCRIPTION_CANCELLED_MESSAGE)
            self.assertEqual(entries[keys[2]]["status"], "failed")
            self.assertIsNotNone(entries[keys[2]]["nextRetryAt"])
            later = 1000 + 10 ** 7
            for scan_time in (later, later + 3600):
                self.assertEqual(
                    reloaded.reserve_archive(keys[0], candidates[0], record["id"], now=scan_time),
                    module.RESERVE_CANCELLED,
                )
            self.assertEqual(reloaded.peek_archive(keys[1], now=later), module.RESERVE_CANCELLED)
            self.assertEqual(reloaded.archive_summary()["skipped"], 2)
            rows = {row["archiveKey"]: row
                    for row in config_module._subscription_history_entries(entries)}
            self.assertEqual([rows[key]["status"] for key in keys],
                             ["cancelled", "cancelled", "failed"])

            forgotten, error = reloaded.forget_archive_entry(keys[0])
            self.assertTrue(forgotten, error)
            self.assertEqual(
                reloaded.reserve_archive(keys[0], candidates[0], record["id"], now=later),
                module.RESERVE_OK,
            )

    def test_removed_subscription_can_be_restored_without_resetting_its_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "undo.json")
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel",
                interval_minutes=30,
                enabled=False,
                title="Astra channel",
            )
            self.assertIsNone(error)
            removed, error = store.remove_subscription(record["id"])
            self.assertTrue(removed)
            self.assertIsNone(error)

            restored, error = store.restore_subscription(record)
            self.assertIsNone(error)
            self.assertEqual(restored["id"], record["id"])
            self.assertEqual(restored["url"], record["url"])
            self.assertFalse(restored["enabled"])
            self.assertEqual(store.get_subscription(record["id"])["title"], "Astra channel")

    def test_subscription_removal_undo_survives_a_new_store_instance(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "undo.json"
            store = self._store(path)
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel",
                interval_minutes=30,
                title="Astra channel",
            )
            self.assertIsNone(error)
            removed, error = store.remove_subscription_with_undo(record["id"])
            self.assertIsNone(error)
            self.assertEqual(removed["id"], record["id"])
            self.assertEqual(store.list_subscriptions(), [])

            reopened = self._store(path)
            snapshot = reopened.load_removal_undo()
            self.assertEqual(snapshot["id"], record["id"])
            restored, error = reopened.restore_subscription(snapshot)
            self.assertIsNone(error)
            self.assertEqual(restored["id"], record["id"])
            self.assertTrue(reopened.clear_removal_undo())
            self.assertIsNone(reopened.load_removal_undo())

    def test_failed_archive_claims_back_off_and_stop_after_three_attempts(self):
        subs = subscriptions_module()
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "retry.json")
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel"
            )
            self.assertIsNone(error)
            candidate = {
                "id": "video-retry",
                "url": "https://www.youtube.com/watch?v=video-retry",
                "title": "Retry me",
            }
            key = ad.subscription_archive_key(candidate)

            self.assertEqual(store.reserve_archive(key, candidate, record["id"], now=1000),
                             subs.RESERVE_OK)
            self.assertTrue(store.release_archive(key, "members-only", now=1000))
            first = store.archive_entries()[key]
            self.assertEqual(first["attempts"], 1)
            self.assertEqual(first["nextRetryAt"], 1000 + ad.SUBSCRIPTION_RETRY_BASE_SECONDS)

            download_candidate = {
                "id": "video-download-failure",
                "url": "https://www.youtube.com/watch?v=video-download-failure",
                "title": "Download failure",
            }
            download_key = ad.subscription_archive_key(download_candidate)
            self.assertEqual(
                store.reserve_archive(download_key, download_candidate, record["id"], now=1000),
                subs.RESERVE_OK,
            )
            self.assertTrue(store.mark_archive_queued(download_key, "dl_failed", now=1000))
            self.assertEqual(
                store.mark_download("dl_failed", "failed", "HTTP 403", now=1000),
                1,
            )
            self.assertEqual(
                store.archive_entries()[download_key]["nextRetryAt"],
                1000 + ad.SUBSCRIPTION_RETRY_BASE_SECONDS,
            )

            self.assertEqual(
                store.reserve_archive(key, candidate, record["id"], now=1100),
                subs.RESERVE_RETRY_BACKOFF,
            )
            self.assertEqual(store.reserve_archive(key, candidate, record["id"], now=1300),
                             subs.RESERVE_OK)
            self.assertEqual(store.archive_entries()[key]["attempts"], 2)
            self.assertTrue(store.release_archive(key, "members-only", now=1300))
            self.assertEqual(store.archive_entries()[key]["nextRetryAt"], 1900)

            self.assertEqual(store.reserve_archive(key, candidate, record["id"], now=1900),
                             subs.RESERVE_OK)
            self.assertEqual(store.archive_entries()[key]["attempts"], 3)
            self.assertTrue(store.release_archive(key, "members-only", now=1900))
            self.assertEqual(store.archive_entries()[key]["nextRetryAt"], 3100)
            self.assertEqual(
                store.reserve_archive(key, candidate, record["id"], now=3100),
                subs.RESERVE_RETRY_EXHAUSTED,
            )

    def test_long_url_only_archive_keys_remain_distinct_under_the_key_bound(self):
        prefix = "https://www.youtube.com/watch?v=" + ("a" * 390)
        first = {"url": prefix + "1"}
        second = {"url": prefix + "2"}

        first_key = ad.subscription_archive_key(first)
        second_key = ad.subscription_archive_key(second)

        self.assertNotEqual(first_key, second_key)
        self.assertLessEqual(len(first_key), 430)
        self.assertLessEqual(len(second_key), 430)
        self.assertTrue(first_key.startswith("url-sha256:"))

    def test_loading_an_old_long_url_key_migrates_it_to_a_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            first_url = "https://www.youtube.com/watch?v=" + ("b" * 410) + "1"
            path = Path(tmp) / "legacy-archive.json"
            path.write_text(json.dumps({
                "schemaVersion": ad.SUBSCRIPTION_SCHEMA_VERSION,
                "subscriptions": [],
                "archive": {
                    "url:legacy-truncated-key": {
                        "url": first_url,
                        "status": "complete",
                    },
                },
            }), encoding="utf-8")

            store = self._store(path)
            keys = set(store.archive_entries())

        self.assertEqual(keys, {ad.subscription_archive_key({"url": first_url})})

    def test_manual_rescan_resets_the_retry_budget_and_names_gave_up_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "manager-retry.json")
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel"
            )
            self.assertIsNone(error)
            entries = [{
                "id": "video-retry",
                "url": "https://www.youtube.com/watch?v=video-retry",
                "title": "Members-only upload",
            }]
            enqueues = []
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: (entries, None),
                enqueue=lambda *_args: enqueues.append("attempt") or (
                    None, "members-only"
                ),
            )

            for stamp in (1000, 1300, 1900):
                result = manager.scan_subscription(record["id"], now=stamp)
                self.assertEqual(result["queued"], 0)
                self.assertIn("members-only", result["error"])
            exhausted = manager.scan_subscription(record["id"], now=3100)
            self.assertEqual(exhausted["skipped"], 1)
            self.assertIn("Members-only upload", exhausted["error"])
            self.assertIn("after 3 attempts", exhausted["error"])
            self.assertEqual(len(enqueues), 3)

            manual = manager.scan_subscription(
                record["id"], now=3200, manual=True
            )
            self.assertIn("members-only", manual["error"])
            self.assertEqual(len(enqueues), 4)
            key = ad.subscription_archive_key(entries[0])
            self.assertEqual(store.archive_entries()[key]["attempts"], 1)
            self.assertEqual(
                store.archive_entries()[key]["nextRetryAt"],
                3200 + ad.SUBSCRIPTION_RETRY_BASE_SECONDS,
            )

    def test_scheduler_enqueues_new_uploads_once_and_dedupes_after_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "subscriptions.json"
            store = self._store(path)
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel",
                interval_minutes=5,
            )
            self.assertIsNone(error)
            calls = []
            entries = [
                {"id": "video-001", "url": "video-001", "title": "First upload"},
                {"id": "video-001", "url": "video-001", "title": "Duplicate listing"},
                {"id": "video-002", "url": "video-002", "title": "Second upload"},
            ]

            def enqueue(_subscription, candidate, _archive_key):
                download_id = f"dl_{candidate['id']}"
                calls.append(download_id)
                return download_id, None

            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: (entries, None),
                enqueue=enqueue,
                status_reader=lambda _download_id: "complete",
                clock=lambda: 1000.0,
            )
            first = manager.scan_subscription(record["id"], now=1000.0)
            self.assertEqual(first["queued"], 2)
            self.assertEqual(first["skipped"], 1)
            self.assertEqual(calls, ["dl_video-001", "dl_video-002"])

            restored_store = self._store(path)
            restored_calls = []
            restored_manager = ad.SubscriptionManager(
                store=restored_store,
                probe=lambda _url: (entries, None),
                enqueue=lambda *_args: restored_calls.append("unexpected") or ("dl", None),
                clock=lambda: 2000.0,
            )
            second = restored_manager.scan_subscription(record["id"], now=2000.0)
            self.assertEqual(second["queued"], 0)
            self.assertEqual(second["skipped"], 3)
            self.assertEqual(restored_calls, [])

    def test_interrupted_queue_claim_reconciles_from_download_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "subscriptions.json"
            store = self._store(path)
            record, error = store.add_subscription("https://www.youtube.com/@astra-channel")
            self.assertIsNone(error)
            candidate = {
                "id": "video-003",
                "url": "https://www.youtube.com/watch?v=video-003",
                "title": "Interrupted upload",
            }
            key = ad.subscription_archive_key(candidate)
            self.assertEqual(store.reserve_archive(key, candidate, record["id"]),
                             subscriptions_module().RESERVE_OK)
            download = ad.Download(
                "dl_subscription_3",
                candidate["url"],
                title=candidate["title"],
                subscription_id=record["id"],
                archive_key=key,
            )
            self.assertTrue(store.reconcile_downloads([download]))
            entry = store.archive_entries()[key]
            self.assertEqual(entry["status"], "queued")
            self.assertEqual(entry["downloadId"], download.id)

    def test_subscription_linkage_survives_download_queue_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue_path = Path(tmp) / "download-queue.json"
            config = FakeConfig({"DownloadPath": tmp, "AudioDownloadPath": tmp})
            manager = ad.DownloadManager(config, FakeHistory(), queue_path=queue_path)
            self.assertTrue(manager.pause_intake())
            download_id, error = manager.start_download(
                "https://www.youtube.com/watch?v=queueSubscription",
                title="Queued subscription upload",
                subscription_id="sub_queue",
                archive_key="id:queueSubscription",
            )
            self.assertIsNone(error)
            persisted = json.loads(queue_path.read_text(encoding="utf-8"))
            record = persisted["downloads"][0]
            self.assertEqual(record["subscriptionId"], "sub_queue")
            self.assertEqual(record["archiveKey"], "id:queueSubscription")

            restored = ad.DownloadManager(config, FakeHistory(), queue_path=queue_path)
            self.assertEqual(restored.downloads[download_id].subscription_id, "sub_queue")
            self.assertEqual(restored.downloads[download_id].archive_key, "id:queueSubscription")

    def test_subscription_state_sanitizes_malformed_counters_and_paused_schedule(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "subscriptions.json"
            path.write_text(json.dumps({
                "schemaVersion": ad.SUBSCRIPTION_SCHEMA_VERSION,
                "subscriptions": [{
                    "id": "sub_malformed",
                    "url": "https://www.youtube.com/@astra-channel",
                    "enabled": False,
                    "nextScanAt": None,
                    "lastQueued": "not-a-number",
                    "lastSkipped": "bad",
                }],
                "archive": {},
            }), encoding="utf-8")
            store = self._store(path)
            record = store.list_subscriptions()[0]
            self.assertFalse(record["enabled"])
            self.assertIsNone(record["nextScanAt"])
            self.assertEqual(record["lastQueued"], 0)
            self.assertEqual(record["lastSkipped"], 0)

    def test_subscription_load_clamps_a_future_scan_to_one_interval(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "future.json"
            path.write_text(json.dumps({
                "schemaVersion": ad.SUBSCRIPTION_SCHEMA_VERSION,
                "subscriptions": [{
                    "id": "sub_future",
                    "url": "https://www.youtube.com/@astra-channel",
                    "intervalMinutes": 15,
                    "enabled": True,
                    "nextScanAt": 9999999999,
                }],
                "archive": {},
            }), encoding="utf-8")
            store = self._store(path, clock=lambda: 1000.0)
            self.assertEqual(store.list_subscriptions()[0]["nextScanAt"], 1900.0)

    def test_subscription_load_preserves_over_cap_archive_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "archive-bound.json"
            entries = {
                "failed": {
                    "status": "failed", "updatedAt": 5000,
                    "url": "https://www.youtube.com/watch?v=failed",
                },
                "complete": {
                    "status": "complete", "updatedAt": 6000,
                    "url": "https://www.youtube.com/watch?v=complete",
                },
                "queued": {
                    "status": "queued", "updatedAt": 1000,
                    "url": "https://www.youtube.com/watch?v=queued",
                },
            }
            path.write_text(json.dumps({
                "schemaVersion": ad.SUBSCRIPTION_SCHEMA_VERSION,
                "subscriptions": [],
                "archive": entries,
            }), encoding="utf-8")
            store = ad.SubscriptionStore(
                path=path,
                reader=ad.load_json_file,
                writer=ad.atomic_write_json,
                max_archive_entries=2,
            )
            self.assertEqual(
                set(store.archive_entries()), {"failed", "complete", "queued"}
            )

    def test_subscription_routes_cover_crud_and_auth_boundary(self):
        token = "s" * 32
        config = FakeConfig({"ServerToken": token})
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "subscriptions.json")
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: ([], None),
                enqueue=lambda *_args: ("dl", None),
            )
            api = ad.create_api(
                config,
                ad.DownloadManager(config, FakeHistory()),
                FakeHistory(),
                subscriptions=manager,
            )
            client = api.test_client()
            headers = {"X-Auth-Token": token, "Host": "127.0.0.1"}
            denied = client.get("/subscriptions", headers={"Host": "127.0.0.1"})
            self.assertEqual(denied.status_code, 401)
            created = client.post(
                "/subscriptions",
                json={"url": "https://www.youtube.com/@astra-channel", "intervalMinutes": 30},
                headers=headers,
            )
            self.assertEqual(created.status_code, 201, created.get_json())
            sub_id = created.get_json()["id"]
            listed = client.get("/subscriptions", headers=headers)
            self.assertEqual(listed.status_code, 200)
            self.assertEqual(listed.get_json()["subscriptions"][0]["id"], sub_id)
            updated = client.patch(
                f"/subscriptions/{sub_id}",
                json={"enabled": False},
                headers=headers,
            )
            self.assertEqual(updated.status_code, 200)
            self.assertFalse(updated.get_json()["enabled"])
            removed = client.delete(f"/subscriptions/{sub_id}", headers=headers)
            self.assertEqual(removed.status_code, 200)
            self.assertTrue(removed.get_json()["removed"])

    def test_the_api_refuses_a_subscription_folder_it_could_not_write_to(self):
        token = "s" * 32
        with tempfile.TemporaryDirectory() as tmp:
            allowed = Path(tmp) / "downloads"
            allowed.mkdir()
            config = FakeConfig({
                "ServerToken": token, "DownloadPath": str(allowed),
            })
            store = self._store(Path(tmp) / "subscriptions.json")
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: ([], None),
                enqueue=lambda *_args: ("dl", None),
            )
            api = ad.create_api(
                config,
                ad.DownloadManager(config, FakeHistory()),
                FakeHistory(),
                subscriptions=manager,
            )
            client = api.test_client()
            headers = {"X-Auth-Token": token, "Host": "127.0.0.1"}

            # Stored unchecked, this failed once per video on every scan from
            # then on, and the subscription itself read as configured.
            rejected = client.post(
                "/subscriptions",
                json={
                    "url": "https://www.youtube.com/@astra-channel",
                    "outputDir": "relative/path",
                },
                headers=headers,
            )
            self.assertEqual(rejected.status_code, 400, rejected.get_json())
            self.assertEqual(
                rejected.get_json()["code"], "invalid-subscription-output-dir"
            )
            self.assertEqual(manager.list_subscriptions(), [])

            outside = client.post(
                "/subscriptions",
                json={
                    "url": "https://www.youtube.com/@astra-channel",
                    "outputDir": str(Path(tmp) / "elsewhere"),
                },
                headers=headers,
            )
            self.assertEqual(outside.status_code, 400, outside.get_json())
            self.assertEqual(manager.list_subscriptions(), [])

            created = client.post(
                "/subscriptions",
                json={
                    "url": "https://www.youtube.com/@astra-channel",
                    "outputDir": str(allowed / "feed"),
                },
                headers=headers,
            )
            self.assertEqual(created.status_code, 201, created.get_json())
            self.assertEqual(
                created.get_json()["outputDir"], str(allowed / "feed")
            )

            patched = client.patch(
                f"/subscriptions/{created.get_json()['id']}",
                json={"outputDir": "still relative"},
                headers=headers,
            )
            self.assertEqual(patched.status_code, 400, patched.get_json())

    def test_the_api_refuses_an_unreadable_audio_language(self):
        # Stored as "automatic" with a 200, while the GUI refused the same text.
        token = "s" * 32
        with tempfile.TemporaryDirectory() as tmp:
            config = FakeConfig({"ServerToken": token, "DownloadPath": tmp})
            store = self._store(Path(tmp) / "subscriptions.json")
            manager = ad.SubscriptionManager(
                store=store, probe=lambda _url: ([], None),
                enqueue=lambda *args: ("dl", None))
            client = ad.create_api(
                config, ad.DownloadManager(config, FakeHistory()), FakeHistory(),
                subscriptions=manager,
            ).test_client()
            headers = {"X-Auth-Token": token, "Host": "127.0.0.1"}
            refused = client.post("/subscriptions", json={
                "url": "https://www.youtube.com/@astra-channel",
                "audioLanguage": "english!!",
            }, headers=headers)
            self.assertEqual(refused.status_code, 400, refused.get_json())
            self.assertEqual(refused.get_json()["code"], "invalid-audio-language")
            self.assertEqual(store.list_subscriptions(), [])

            created = client.post("/subscriptions", json={
                "url": "https://www.youtube.com/@astra-channel",
                "audioLanguage": "es-us",
            }, headers=headers)
            self.assertEqual(created.status_code, 201, created.get_json())
            self.assertEqual(created.get_json()["audioLanguage"], "es-US")
            sub_id = created.get_json()["id"]
            refused = client.patch(
                f"/subscriptions/{sub_id}", json={"audioLanguage": 7}, headers=headers)
            self.assertEqual(refused.status_code, 400, refused.get_json())
            self.assertEqual(refused.get_json()["code"], "invalid-audio-language")
            self.assertEqual(store.get_subscription(sub_id)["audioLanguage"], "es-US")

    def test_the_api_saves_filters_and_previews_them_without_queueing(self):
        token = "s" * 32
        with tempfile.TemporaryDirectory() as tmp:
            config = FakeConfig({"ServerToken": token, "DownloadPath": tmp})
            store = self._store(Path(tmp) / "subscriptions.json")
            queued = []
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: ([
                    {"id": "keep000001a", "title": "Tutorial one"},
                    {"id": "skip000001a", "title": "Vlog"},
                ], None),
                enqueue=lambda *args: (queued.append(args), ("dl", None))[1],
            )
            client = ad.create_api(
                config, ad.DownloadManager(config, FakeHistory()), FakeHistory(),
                subscriptions=manager,
            ).test_client()
            headers = {"X-Auth-Token": token, "Host": "127.0.0.1"}

            created = client.post("/subscriptions", json={
                "url": "https://www.youtube.com/@astra-channel",
                "includeTitleRegex": "tutorial",
            }, headers=headers)
            self.assertEqual(created.status_code, 201, created.get_json())
            sub_id = created.get_json()["id"]
            self.assertEqual(created.get_json()["includeTitleRegex"], "tutorial")

            preview = client.post(
                f"/subscriptions/{sub_id}/preview", json={}, headers=headers)
            self.assertEqual(preview.status_code, 200, preview.get_json())
            body = preview.get_json()
            self.assertEqual([item["title"] for item in body["matched"]], ["Tutorial one"])
            self.assertEqual(body["skipped"][0]["reason"], "title-not-included")
            self.assertEqual(queued, [])

            bad = client.patch(f"/subscriptions/{sub_id}", json={
                "excludeTitleRegex": "(unclosed",
            }, headers=headers)
            self.assertEqual(bad.status_code, 400, bad.get_json())
            self.assertEqual(store.get_subscription(sub_id)["excludeTitleRegex"], "")

    def test_subscription_scan_endpoint_is_rate_limited(self):
        token = "s" * 32

        class FakeSubscriptions:
            def request_scan(self, subscription_id):
                return {"id": subscription_id, "scheduled": True}, None

        config = FakeConfig({"ServerToken": token})
        api = ad.create_api(
            config,
            ad.DownloadManager(config, FakeHistory()),
            FakeHistory(),
            subscriptions=FakeSubscriptions(),
        )
        client = api.test_client()
        headers = {"X-Auth-Token": token, "Host": "127.0.0.1"}

        responses = [
            client.post("/subscriptions/sub_1/scan", headers=headers)
            for _ in range(ad.RATE_LIMIT_DOWNLOAD_MAX + 1)
        ]

        self.assertEqual(
            [response.status_code for response in responses[:-1]],
            [202] * ad.RATE_LIMIT_DOWNLOAD_MAX,
        )
        self.assertEqual(responses[-1].status_code, 429)
        self.assertEqual(
            responses[-1].get_json()["code"], "subscription-scan-rate-limited"
        )
        self.assertIn("Retry-After", responses[-1].headers)

    def test_manual_scan_claims_before_thread_start_and_coalesces_requests(self):
        release = threading.Event()
        probe_started = threading.Event()
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "manual-scan.json")
            record, error = store.add_subscription("https://www.youtube.com/@manual")
            self.assertIsNone(error)

            def probe(_url):
                probe_started.set()
                release.wait(15)
                return [], None

            manager = ad.SubscriptionManager(
                store=store,
                probe=probe,
                enqueue=lambda *_args: ("dl", None),
            )
            first, error = manager.request_scan(record["id"])
            self.assertIsNone(error)
            self.assertTrue(first["scheduled"])
            second, error = manager.request_scan(record["id"])
            self.assertIsNone(error)
            self.assertEqual(second, {
                "id": record["id"], "scheduled": False, "scanning": True
            })
            self.assertTrue(probe_started.wait(15))
            release.set()
            deadline = time.time() + 15
            while manager.snapshot()["scanning"] and time.time() < deadline:
                time.sleep(0.01)
            self.assertEqual(manager.snapshot()["scanning"], [])

    def test_manual_scan_exception_is_logged_and_releases_claim(self):
        logs = []
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "manual-error.json")
            record, error = store.add_subscription("https://www.youtube.com/@manual-error")
            self.assertIsNone(error)
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: ([], None),
                enqueue=lambda *_args: ("dl", None),
                logger=logs.append,
            )

            def fail_scan(*_args, **_kwargs):
                raise RuntimeError("manual probe exploded")

            manager.scan_subscription = fail_scan
            result, error = manager.request_scan(record["id"])
            self.assertIsNone(error)
            self.assertTrue(result["scheduled"])
            deadline = time.time() + 15
            while not logs and time.time() < deadline:
                time.sleep(0.01)

            self.assertTrue(any("manual probe exploded" in message for message in logs))
            self.assertEqual(manager.snapshot()["scanning"], [])

    def test_stopping_a_scan_breaks_before_the_next_candidate(self):
        entries = [
            {
                "id": f"stop-video-{index}",
                "title": f"Stop {index}",
                "url": f"https://www.youtube.com/watch?v=stop-video-{index}",
            }
            for index in range(3)
        ]
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "stop-scan.json")
            record, error = store.add_subscription("https://www.youtube.com/@stop")
            self.assertIsNone(error)
            queued = []
            manager = None

            def enqueue(_subscription, candidate, _key):
                queued.append(candidate["id"])
                if len(queued) == 1:
                    manager._stop.set()
                return f"dl_{candidate['id']}", None

            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: (entries, None),
                enqueue=enqueue,
            )
            result = manager.scan_subscription(record["id"])

        self.assertEqual(result["queued"], 1)
        self.assertEqual(queued, ["stop-video-0"])

    def test_stop_logs_when_the_scheduler_thread_outlives_the_timeout(self):
        logs = []

        class StuckThread:
            def is_alive(self):
                return True

            def join(self, timeout):
                self.timeout = timeout

        with tempfile.TemporaryDirectory() as tmp:
            manager = ad.SubscriptionManager(
                store=self._store(Path(tmp) / "stop-timeout.json"),
                probe=lambda _url: ([], None),
                enqueue=lambda *_args: ("dl", None),
                logger=logs.append,
            )
            manager._thread = StuckThread()

            manager.stop(timeout=0.1)

        self.assertTrue(any("stop timed out" in message for message in logs))

    def test_subscription_persistence_failure_is_a_retryable_server_error(self):
        token = "s" * 32
        config = FakeConfig({"ServerToken": token})

        def fail_write(*_args, **_kwargs):
            raise OSError("disk full")

        with tempfile.TemporaryDirectory() as tmp:
            store = ad.SubscriptionStore(
                path=Path(tmp) / "subscriptions.json",
                writer=fail_write,
                logger=lambda _message: None,
            )
            manager = ad.SubscriptionManager(
                store=store,
                probe=lambda _url: ([], None),
                enqueue=lambda *_args: ("dl", None),
            )
            api = ad.create_api(
                config,
                ad.DownloadManager(config, FakeHistory()),
                FakeHistory(),
                subscriptions=manager,
            )

            response = api.test_client().post(
                "/subscriptions",
                json={"url": "https://www.youtube.com/@persistence-failure"},
                headers={"X-Auth-Token": token, "Host": "127.0.0.1"},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["code"], "subscription-persistence-failed")
        self.assertIn("disk space", response.get_json()["error"])


    def test_subscription_scan_registers_shared_yt_dlp_activity(self):
        registry = ad.YTDLPActivityRegistry()
        scan_started = threading.Event()
        release_scan = threading.Event()
        with tempfile.TemporaryDirectory() as tmp:
            store = self._store(Path(tmp) / "subscriptions.json")
            record, error = store.add_subscription(
                "https://www.youtube.com/@astra-channel", now=1000,
            )
            self.assertIsNone(error)

            def probe(_url):
                scan_started.set()
                release_scan.wait(15)
                return [], None

            subscription_manager = ad.SubscriptionManager(
                store=store,
                probe=probe,
                enqueue=lambda *_args: (None, "not used"),
                activity_registry=registry,
            )
            queue_manager = ad.DownloadManager(FakeConfig(), FakeHistory())
            queue_manager._dependencies['ytdlp_activity_count'] = registry.active_count
            worker = threading.Thread(
                target=lambda: subscription_manager.scan_subscription(
                    record['id'], now=1000,
                ),
                daemon=True,
            )
            worker.start()
            self.assertTrue(scan_started.wait(15), "subscription probe did not start")
            self.assertEqual(registry.active_count(), 1)
            self.assertEqual(queue_manager.active_count(), 1)
            release_scan.set()
            worker.join(2)

        self.assertFalse(worker.is_alive())
        self.assertEqual(registry.active_count(), 0)


class ArchiveExtractionBoundaryTests(unittest.TestCase):
    def _archive(self, root, entries):
        path = Path(root) / 'helper.zip'
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for name, payload in entries:
                archive.writestr(name, payload)
        return path

    def test_exact_nested_executable_extracts_atomically(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = self._archive(tmp, [('bundle/bin/deno.exe', b'MZ valid')])
            destination = Path(tmp) / 'deno.exe'
            result = ad.extract_archive_executable_atomic(
                archive, destination, 'deno.exe', max_bytes=32,
            )
            self.assertEqual(result, destination)
            self.assertEqual(destination.read_bytes(), b'MZ valid')

    def test_suffix_lookalike_is_rejected_and_existing_binary_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = self._archive(tmp, [('bundle/evildeno.exe', b'MZ evil')])
            destination = Path(tmp) / 'deno.exe'
            destination.write_bytes(b'known-good')
            with self.assertRaisesRegex(RuntimeError, 'was not found'):
                ad.extract_archive_executable_atomic(
                    archive, destination, 'deno.exe', max_bytes=32,
                )
            self.assertEqual(destination.read_bytes(), b'known-good')

    def test_duplicate_exact_executables_are_rejected_as_ambiguous(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = self._archive(tmp, [
                ('one/ffmpeg.exe', b'first'),
                ('two/ffmpeg.exe', b'second'),
            ])
            destination = Path(tmp) / 'ffmpeg.exe'
            with self.assertRaisesRegex(RuntimeError, 'multiple ffmpeg.exe'):
                ad.extract_archive_executable_atomic(
                    archive, destination, 'ffmpeg.exe', max_bytes=32,
                )
            self.assertFalse(destination.exists())

    def test_expanded_executable_over_limit_is_rejected_and_temp_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = self._archive(tmp, [('ffmpeg.exe', b'x' * 33)])
            destination = Path(tmp) / 'ffmpeg.exe'
            with self.assertRaisesRegex(RuntimeError, 'expands to 33 bytes'):
                ad.extract_archive_executable_atomic(
                    archive, destination, 'ffmpeg.exe', max_bytes=32,
                )
            self.assertFalse(destination.exists())
            self.assertEqual(list(Path(tmp).glob('.ffmpeg.exe.*.extract')), [])


class SubscriptionScanReportingTests(unittest.TestCase):
    """A scan that cannot write says so instead of reporting a quiet skip."""

    ENTRIES = [
        {"id": "vid0000001", "title": "First",
         "url": "https://www.youtube.com/watch?v=vid0000001"},
        {"id": "vid0000002", "title": "Second",
         "url": "https://www.youtube.com/watch?v=vid0000002"},
    ]

    def _manager(self, tmpdir, name, failing_after=None):
        subs = subscriptions_module()
        store = subs.SubscriptionStore(path=Path(tmpdir) / name)
        record, error = store.add_subscription("https://www.youtube.com/@astra")
        self.assertIsNone(error)
        if failing_after is not None:
            original = store._save_locked
            calls = {"n": 0}

            def failing_save():
                calls["n"] += 1
                return original() if calls["n"] <= failing_after else False

            store._save_locked = failing_save
        manager = subs.SubscriptionManager(
            store=store,
            probe=lambda _url: (self.ENTRIES, None),
            enqueue=lambda _sub, candidate, _key: (f"dl_{candidate['id']}", None),
        )
        return manager, record

    def test_a_healthy_scan_queues_everything(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager, record = self._manager(tmpdir, "ok.json")
            result = manager.scan_subscription(record["id"])
        self.assertEqual((result["queued"], result["skipped"], result["error"]),
                         (2, 0, ""))

    def test_a_second_scan_skips_what_it_already_has(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager, record = self._manager(tmpdir, "seen.json")
            manager.scan_subscription(record["id"])
            result = manager.scan_subscription(record["id"])
        self.assertEqual((result["queued"], result["skipped"], result["error"]),
                         (0, 2, ""))

    def test_an_unwritable_archive_is_an_error_not_a_skip(self):
        # This is the case a single boolean collapsed into the one above: the
        # scheduler runs unattended, so a channel that silently stopped
        # downloading reported itself as fully up to date.
        with tempfile.TemporaryDirectory() as tmpdir:
            manager, record = self._manager(tmpdir, "full.json", failing_after=1)
            result = manager.scan_subscription(record["id"])
        self.assertEqual(result["queued"], 0)
        self.assertEqual(result["skipped"], 0)
        self.assertIn("disk space", result["error"])

    def test_a_repeated_failure_is_reported_once(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager, record = self._manager(tmpdir, "dupe.json", failing_after=1)
            result = manager.scan_subscription(record["id"])
        self.assertEqual(result["error"].count("disk space"), 1)

    def test_the_reserve_outcomes_are_three_distinct_values(self):
        subs = subscriptions_module()
        self.assertEqual(
            len({subs.RESERVE_OK, subs.RESERVE_ALREADY_PRESENT,
                 subs.RESERVE_SAVE_FAILED}),
            3,
        )


class SubscriptionArchiveManagerTests(unittest.TestCase):
    """A subscription carries its own delivery, and its archive is editable."""

    def _store(self, tmpdir, existing=None):
        path = Path(tmpdir) / "subscriptions.json"
        if existing is not None:
            path.write_text(json.dumps(existing), encoding="utf-8")
        return subscriptions_module().SubscriptionStore(
            path=path,
            reader=lambda p, fallback: (
                json.loads(Path(p).read_text(encoding="utf-8"))
                if Path(p).exists() else fallback
            ),
            writer=lambda p, data: Path(p).write_text(
                json.dumps(data), encoding="utf-8"),
            logger=lambda _message: None,
            normalize_url=lambda value: ad.normalize_url(value),
            is_youtube_url=lambda value: ad.is_youtube_url(value),
            clean_text=ad.clean_text,
            clamp_int=ad.clamp_int,
            coerce_bool=ad.coerce_bool,
        )

    def _captured(self, store, sub_id, video_id, *, now=100,
                  file_path="", height=720):
        module = subscriptions_module()
        candidate = {
            "id": video_id,
            "url": f"https://www.youtube.com/watch?v={video_id}0000000",
            "title": f"Upload {video_id}",
        }
        key = module.subscription_archive_key(candidate)
        store.reserve_archive(key, candidate, sub_id, now=now)
        store.mark_archive_queued(key, f"dl_{video_id}", now=now)
        store.mark_download(
            f"dl_{video_id}", "complete", now=now + 1,
            delivered_height=height, file_path=file_path,
        )
        return key, candidate

    def test_a_scan_that_saw_the_whole_source_marks_what_vanished(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            sub_id = record["id"]
            kept_key, kept = self._captured(store, sub_id, "keep")
            gone_key, gone = self._captured(store, sub_id, "gone")

            # First complete scan: both are still listed, so both are seen and
            # neither is missing. Nothing can be called missing before there
            # is a sighting to compare against.
            store.mark_scan_sightings(
                sub_id, [kept_key, gone_key], complete_listing=True, now=300)
            self.assertFalse(store.archive_entry(gone_key)["missingUpstream"])

            # Second complete scan without it: deleted upstream.
            store.mark_scan_sightings(
                sub_id, [kept_key], complete_listing=True, now=400)
            self.assertTrue(store.archive_entry(gone_key)["missingUpstream"])
            self.assertFalse(store.archive_entry(kept_key)["missingUpstream"])

            # Nothing was deleted: the record, its file and its claim survive.
            entry = store.archive_entry(gone_key)
            self.assertEqual(entry["status"], "complete")
            self.assertEqual(entry["title"], "Upload gone")
            self.assertEqual(
                store.reserve_archive(gone_key, gone, sub_id, now=500),
                subscriptions_module().RESERVE_ALREADY_PRESENT,
                "a missing item is flagged, not re-queued behind the user's back",
            )

    def test_a_truncated_scan_never_calls_anything_missing(self):
        # The scan is bounded, so an old upload legitimately falls out of the
        # window as new ones arrive. Calling that a deletion would flag half
        # a large channel.
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            sub_id = record["id"]
            key, _candidate = self._captured(store, sub_id, "old")
            store.mark_scan_sightings(
                sub_id, [key], complete_listing=True, now=300)
            store.mark_scan_sightings(
                sub_id, [], complete_listing=False, now=400)
            self.assertFalse(store.archive_entry(key)["missingUpstream"])
            store.mark_scan_sightings(
                sub_id, [], complete_listing=True, now=500)
            self.assertTrue(store.archive_entry(key)["missingUpstream"])

    def test_another_subscriptions_scan_does_not_judge_this_one(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            mine, _error = store.add_subscription(
                "https://www.youtube.com/@mine")
            theirs, _error = store.add_subscription(
                "https://www.youtube.com/@theirs")
            key, _candidate = self._captured(store, mine["id"], "mine")
            store.mark_scan_sightings(
                mine["id"], [key], complete_listing=True, now=300)
            store.mark_scan_sightings(
                theirs["id"], [], complete_listing=True, now=400)
            self.assertFalse(store.archive_entry(key)["missingUpstream"])

    def test_a_returning_video_clears_the_flag(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            sub_id = record["id"]
            key, _candidate = self._captured(store, sub_id, "back")
            store.mark_scan_sightings(
                sub_id, [key], complete_listing=True, now=300)
            store.mark_scan_sightings(
                sub_id, [], complete_listing=True, now=400)
            self.assertTrue(store.archive_entry(key)["missingUpstream"])
            store.mark_scan_sightings(
                sub_id, [key], complete_listing=True, now=500)
            self.assertFalse(store.archive_entry(key)["missingUpstream"])

    def test_a_locally_deleted_file_is_recorded_and_not_refetched(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            media = Path(tmpdir) / "Upload local.mp4"
            media.write_bytes(b"downloaded")
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            sub_id = record["id"]
            key, candidate = self._captured(
                store, sub_id, "local", file_path=str(media))
            self.assertEqual(store.archive_entry(key)["filePath"], str(media))

            media.unlink()
            # The claim outlives the file, which is what stops a silent
            # re-fetch of something the user chose to delete.
            self.assertEqual(
                store.reserve_archive(key, candidate, sub_id, now=600),
                subscriptions_module().RESERVE_ALREADY_PRESENT,
            )
            page = store.archive_page(sub_id)
            row = next(item for item in page["items"] if item["key"] == key)
            self.assertEqual(row["filePath"], str(media))

            # Reversible by the same action that reverses a missing upstream.
            forgotten, error = store.forget_archive_entry(key)
            self.assertTrue(forgotten, error)
            self.assertEqual(
                store.reserve_archive(key, candidate, sub_id, now=700),
                subscriptions_module().RESERVE_OK,
            )

    def test_the_probe_limit_the_scheduler_uses_is_the_probe_s_own(self):
        # The scheduler decides whether a scan saw the whole source by
        # comparing against this number. If the two drift, it either never
        # marks anything or marks a windowed scan's whole tail.
        self.assertEqual(
            subscriptions_module().SUBSCRIPTION_PROBE_LIMIT,
            ad.SUBSCRIPTION_PROBE_LIMIT,
        )

    def test_the_archive_view_reports_both_states(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            media = Path(tmpdir) / "still here.mp4"
            media.write_bytes(b"downloaded")
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            sub_id = record["id"]
            here_key, _c = self._captured(
                store, sub_id, "here", file_path=str(media))
            gone_key, _c = self._captured(
                store, sub_id, "vanished", file_path=str(media) + ".missing")
            store.mark_scan_sightings(
                sub_id, [here_key, gone_key], complete_listing=True, now=300)
            store.mark_scan_sightings(
                sub_id, [here_key], complete_listing=True, now=400)

            rows = {item["key"]: item for item in store.archive_page(sub_id)["items"]}
            self.assertFalse(rows[here_key]["missingUpstream"])
            self.assertTrue(rows[gone_key]["missingUpstream"])
            self.assertTrue(rows[here_key]["filePath"])
            # The store never asks the filesystem; the page's caller does.
            self.assertNotIn("fileMissing", rows[here_key])

    def test_every_archive_field_survives_a_reload(self):
        # `_write_locked` serialises `self._data` verbatim, so a field the
        # loader does not rebuild is written to disk and dropped on the next
        # construction — with every in-process test still green.
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            sub_id = record["id"]
            key, _candidate = self._captured(
                store, sub_id, "durable", file_path=r"D:\Feeds\durable.mp4",
                height=720,
            )
            store.mark_scan_sightings(
                sub_id, [key], complete_listing=True, now=300)
            store.mark_scan_sightings(
                sub_id, [], complete_listing=True, now=400)

            before = store.archive_entry(key)
            after = self._store(tmpdir).archive_entry(key)
            for field in ("deliveredHeight", "filePath", "lastSeenAt",
                          "missingUpstream"):
                with self.subTest(field=field):
                    self.assertEqual(after.get(field), before.get(field), field)
            self.assertEqual(after["deliveredHeight"], 720)
            self.assertTrue(after["missingUpstream"])
            self.assertTrue(after["filePath"])

    def test_an_upgrade_cannot_repeat_forever_under_a_quality_cap(self):
        # A subscription pinned to 720p against a 1080p channel would see
        # 1080 > 720 on every scan and re-download the same 720p file.
        module = subscriptions_module()
        manager = module.SubscriptionManager(
            store=types.SimpleNamespace(
                archive_entry=lambda _key: {
                    "status": "complete", "deliveredHeight": 720,
                },
            ),
            probe=lambda _url: ([], None),
            enqueue=lambda *_args: ("dl", None),
            height_probe=lambda _url: 1080,
        )
        candidate = {"url": "https://www.youtube.com/watch?v=capped000000"}
        self.assertEqual(
            manager._upgrade_height(
                {"upgradeIfBetter": True, "quality": "720"}, "k", candidate),
            720,
            "a capped subscription cannot receive the taller rendition",
        )
        self.assertEqual(
            manager._upgrade_height(
                {"upgradeIfBetter": True, "quality": "1080"}, "k", candidate),
            1080,
        )
        self.assertEqual(
            manager._upgrade_height(
                {"upgradeIfBetter": True, "quality": "best"}, "k", candidate),
            1080,
        )

    def test_an_upgrade_that_reports_no_height_records_what_it_reached_for(self):
        # Otherwise the entry keeps the old lower height and the next scan
        # re-triggers the same upgrade.
        module = subscriptions_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            sub_id = record["id"]
            key, candidate = self._captured(store, sub_id, "noheight", height=720)

            self.assertEqual(
                store.reserve_archive(
                    key, candidate, sub_id, now=300, upgrade_height=1080),
                module.RESERVE_OK,
            )
            store.mark_archive_queued(key, "dl_upgrade", now=300)
            store.mark_download("dl_upgrade", "complete", now=400)
            self.assertEqual(store.archive_entry(key)["deliveredHeight"], 1080)
            # And the same upgrade does not fire again.
            self.assertEqual(
                store.reserve_archive(
                    key, candidate, sub_id, now=500, upgrade_height=1080),
                module.RESERVE_ALREADY_PRESENT,
            )

    def test_one_unusable_entry_does_not_turn_a_window_into_the_whole_source(self):
        # The probe returns up to limit+1. Judging completeness on the count
        # AFTER normalisation dropped a bad entry would call a truncated
        # window complete and flag everything below it as deleted.
        module = subscriptions_module()
        limit = module.SUBSCRIPTION_PROBE_LIMIT
        window = [
            {"id": f"v{index}", "url": f"https://www.youtube.com/watch?v=v{index}000000000",
             "title": f"Upload {index}"}
            for index in range(limit + 1)
        ]
        window[7] = None  # one entry normalisation will drop

        seen = []
        manager = module.SubscriptionManager(
            store=types.SimpleNamespace(
                begin_scan=lambda _sub_id, now=None: {
                    "id": "sub_x", "url": "https://www.youtube.com/@c",
                    "upgradeIfBetter": False,
                },
                reset_archive_retries=lambda *_a, **_k: True,
                batched_saves=lambda: contextlib.nullcontext(
                    types.SimpleNamespace(failed=False)),
                reserve_archive=lambda *_a, **_k: module.RESERVE_ALREADY_PRESENT,
                archive_entry=lambda _key: {},
                mark_scan_sightings=lambda _sub, _keys, complete_listing=False, now=None:
                    seen.append(complete_listing) or 0,
                finish_scan=lambda *_a, **_k: True,
                persistence_error=lambda: "",
                _normalize_url=lambda value: (value, None),
                _is_youtube_url=lambda _value: True,
                _clean_text=lambda value, default="", limit=0: str(value or default),
            ),
            probe=lambda _url: (window, None),
            enqueue=lambda *_args: ("dl", None),
        )
        manager.scan_subscription("sub_x")
        self.assertEqual(
            seen, [False],
            "a full window with one dropped entry is not the whole source",
        )

    def test_a_source_with_exactly_the_limit_is_still_the_whole_source(self):
        module = subscriptions_module()
        limit = module.SUBSCRIPTION_PROBE_LIMIT
        window = [
            {"id": f"v{index}", "url": f"https://www.youtube.com/watch?v=v{index}000000000",
             "title": f"Upload {index}"}
            for index in range(limit)
        ]
        seen = []
        manager = module.SubscriptionManager(
            store=types.SimpleNamespace(
                begin_scan=lambda _sub_id, now=None: {
                    "id": "sub_y", "url": "https://www.youtube.com/@c",
                    "upgradeIfBetter": False,
                },
                reset_archive_retries=lambda *_a, **_k: True,
                batched_saves=lambda: contextlib.nullcontext(
                    types.SimpleNamespace(failed=False)),
                reserve_archive=lambda *_a, **_k: module.RESERVE_ALREADY_PRESENT,
                archive_entry=lambda _key: {},
                mark_scan_sightings=lambda _sub, _keys, complete_listing=False, now=None:
                    seen.append(complete_listing) or 0,
                finish_scan=lambda *_a, **_k: True,
                persistence_error=lambda: "",
                _normalize_url=lambda value: (value, None),
                _is_youtube_url=lambda _value: True,
                _clean_text=lambda value, default="", limit=0: str(value or default),
            ),
            probe=lambda _url: (window, None),
            enqueue=lambda *_args: ("dl", None),
        )
        manager.scan_subscription("sub_y")
        self.assertEqual(seen, [True])

    def test_the_api_accepts_every_delivery_field_the_record_carries(self):
        # The record carries six; a tuple listing five makes the sixth a 400
        # on both POST and PATCH, which is how the upgrade setting became
        # unreachable over HTTP while the GUI worked.
        import routes

        source = inspect.getsource(routes)
        declared = re.search(
            r"SUBSCRIPTION_DELIVERY_FIELDS = \(([^)]*)\)", source)
        self.assertIsNotNone(declared)
        wire_fields = set(re.findall(r'"([A-Za-z]+)"', declared.group(1)))
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
        carried = set(subscriptions_module().sanitize_subscription_delivery({}))
        self.assertEqual(wire_fields, carried)
        self.assertTrue(carried <= set(record))

    def test_a_subscription_carries_its_own_delivery(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, error = store.add_subscription(
                "https://www.youtube.com/@channel",
                delivery={
                    "outputDir": str(Path(tmpdir) / "Channel"),
                    "format": "mkv",
                    "quality": "1080",
                    "outputTemplate": "%(title)s.%(ext)s",
                    "audioOnly": False,
                },
            )
            self.assertIsNone(error)
            self.assertEqual(record["format"], "mkv")
            self.assertEqual(record["quality"], "1080")
            self.assertEqual(record["outputTemplate"], "%(title)s.%(ext)s")
            self.assertTrue(record["outputDir"].endswith("Channel"))
            self.assertFalse(record["audioOnly"])
            self.assertFalse(record["upgradeIfBetter"])

            # It survives a reload, which is what makes it a setting.
            reloaded = self._store(tmpdir).get_subscription(record["id"])
            self.assertEqual(reloaded["format"], "mkv")

    def test_a_format_the_chosen_kind_cannot_produce_is_dropped(self):
        # Silently turning a requested mp3 into mp4 would deliver something
        # nobody asked for.
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel",
                delivery={"format": "mp3", "audioOnly": False},
            )
            self.assertEqual(record["format"], "")
            updated, error = store.update_subscription(
                record["id"], delivery={"audioOnly": True, "format": "mp3"})
            self.assertIsNone(error)
            self.assertEqual(updated["format"], "mp3")
            self.assertTrue(updated["audioOnly"])

    def test_a_version_one_record_loads_with_the_global_settings(self):
        # The migration: every new field defaults to "use the global
        # setting", which is exactly what a schema-1 record meant.
        legacy = {
            "schemaVersion": 1,
            "subscriptions": [{
                "id": "sub_legacy00000001",
                "url": "https://www.youtube.com/@legacy",
                "title": "Legacy",
                "intervalMinutes": 60,
                "enabled": True,
                "createdAt": 1.0,
                "updatedAt": 1.0,
                "lastScanAt": None,
                "nextScanAt": None,
                "lastError": "",
                "lastQueued": 0,
                "lastSkipped": 0,
            }],
            "archive": {},
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir, legacy)
            record = store.get_subscription("sub_legacy00000001")
            self.assertIsNotNone(record)
            self.assertEqual(record["title"], "Legacy")
            for field in ("outputDir", "format", "quality", "outputTemplate"):
                self.assertEqual(record[field], "", field)
            self.assertFalse(record["audioOnly"])
            self.assertFalse(record["upgradeIfBetter"])
            self.assertEqual(
                subscriptions_module().SUBSCRIPTION_SCHEMA_VERSION, 3)

    def test_a_schema_two_record_migrates_to_three_with_no_filters(self):
        schema_two = {
            "schemaVersion": 2,
            "subscriptions": [{
                "id": "sub_schema2000000001",
                "url": "https://www.youtube.com/@two",
                "title": "Two", "intervalMinutes": 60, "enabled": True,
                "createdAt": 1.0, "updatedAt": 1.0, "lastScanAt": None,
                "nextScanAt": None, "lastError": "", "lastQueued": 0,
                "lastSkipped": 0, "format": "mkv", "audioOnly": False,
            }],
            "archive": {},
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir, schema_two)
            record = store.get_subscription("sub_schema2000000001")
            self.assertEqual(record["format"], "mkv")
            for field in ("includeTitleRegex", "excludeTitleRegex", "uploadedAfter"):
                self.assertEqual(record[field], "", field)
            updated, error = store.update_subscription(
                record["id"], filters={"uploadedAfter": "2026-01-31"})
            self.assertIsNone(error)
            self.assertEqual(updated["uploadedAfter"], "20260131")
            on_disk = json.loads(
                (Path(tmpdir) / "subscriptions.json").read_text(encoding="utf-8"))
            self.assertEqual(on_disk["schemaVersion"], 3)
            self.assertEqual(on_disk["subscriptions"][0]["format"], "mkv")

            _, error = store.update_subscription(
                record["id"], filters={"excludeTitleRegex": "(unclosed"})
            self.assertIn("not a valid regular expression", error)
            self.assertEqual(
                store.get_subscription(record["id"])["excludeTitleRegex"], "",
                "a refused pattern leaves the stored filters alone",
            )

    def test_the_archive_view_lists_what_was_captured(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            sub_id = record["id"]
            for index in range(3):
                candidate = {
                    "id": f"vid{index}",
                    "url": f"https://www.youtube.com/watch?v=vid{index}00000",
                    "title": f"Upload {index}",
                }
                key = subscriptions_module().subscription_archive_key(candidate)
                store.reserve_archive(key, candidate, sub_id, now=100 + index)
                store.mark_archive_queued(key, f"dl{index}", now=100 + index)
                store.mark_download(
                    f"dl{index}", "complete", now=200 + index,
                    delivered_height=720,
                )
            page = store.archive_page(sub_id)
            self.assertEqual(page["total"], 3)
            self.assertEqual(len(page["items"]), 3)
            # Newest first.
            self.assertEqual(page["items"][0]["title"], "Upload 2")
            self.assertEqual(page["items"][0]["status"], "complete")
            self.assertIn("key", page["items"][0])
            self.assertEqual(store.archive_page("sub_other")["total"], 0)

    def test_forgetting_an_entry_lets_the_next_scan_fetch_it_again(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            candidate = {
                "id": "vid1",
                "url": "https://www.youtube.com/watch?v=vid100000000",
                "title": "Upload",
            }
            key = subscriptions_module().subscription_archive_key(candidate)
            store.reserve_archive(key, candidate, record["id"], now=100)
            store.mark_archive_queued(key, "dl1", now=100)
            store.mark_download("dl1", "complete", now=200)

            # While it is captured, a re-scan skips it.
            self.assertEqual(
                store.reserve_archive(key, candidate, record["id"], now=300),
                subscriptions_module().RESERVE_ALREADY_PRESENT,
            )
            forgotten, error = store.forget_archive_entry(key)
            self.assertTrue(forgotten, error)
            self.assertEqual(
                store.reserve_archive(key, candidate, record["id"], now=400),
                subscriptions_module().RESERVE_OK,
            )

    def test_an_item_being_downloaded_now_cannot_be_forgotten(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            candidate = {
                "id": "vid2",
                "url": "https://www.youtube.com/watch?v=vid200000000",
                "title": "Upload",
            }
            key = subscriptions_module().subscription_archive_key(candidate)
            store.reserve_archive(key, candidate, record["id"], now=100)
            store.mark_archive_queued(key, "dl2", now=100)
            forgotten, error = store.forget_archive_entry(key)
            self.assertFalse(forgotten)
            self.assertIn("downloaded now", error)
            self.assertEqual(
                store.reserve_archive(key, candidate, record["id"], now=200),
                subscriptions_module().RESERVE_ALREADY_PRESENT,
                "the claim has to survive a refused forget",
            )
            self.assertEqual(
                store.forget_archive_entry("no-such-key"),
                (False, "That archive entry no longer exists."),
            )

    def test_a_rescan_refetches_only_on_a_strict_upgrade(self):
        module = subscriptions_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            candidate = {
                "id": "vid3",
                "url": "https://www.youtube.com/watch?v=vid300000000",
                "title": "Upload",
            }
            key = module.subscription_archive_key(candidate)
            store.reserve_archive(key, candidate, record["id"], now=100)
            store.mark_archive_queued(key, "dl3", now=100)
            store.mark_download("dl3", "complete", now=200, delivered_height=720)

            for height, reason in (
                (0, "an unknown height is not an upgrade"),
                (480, "a smaller height is not an upgrade"),
                (720, "the same height is not an upgrade"),
            ):
                with self.subTest(height=height):
                    self.assertEqual(
                        store.reserve_archive(
                            key, candidate, record["id"], now=300,
                            upgrade_height=height),
                        module.RESERVE_ALREADY_PRESENT, reason,
                    )
            self.assertEqual(
                store.reserve_archive(
                    key, candidate, record["id"], now=400, upgrade_height=1080),
                module.RESERVE_OK,
                "a strictly taller rendition is the whole point",
            )
            # The height already delivered survives the re-reservation, or the
            # next comparison would have nothing to measure against.
            self.assertEqual(
                store.archive_entry(key)["deliveredHeight"], 720)

    def test_an_entry_with_no_recorded_height_is_left_alone(self):
        module = subscriptions_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            store = self._store(tmpdir)
            record, _error = store.add_subscription(
                "https://www.youtube.com/@channel")
            candidate = {
                "id": "vid4",
                "url": "https://www.youtube.com/watch?v=vid400000000",
                "title": "Audio upload",
            }
            key = module.subscription_archive_key(candidate)
            store.reserve_archive(key, candidate, record["id"], now=100)
            store.mark_archive_queued(key, "dl4", now=100)
            # No height: an audio-only capture, or one from before this field
            # existed. Re-fetching on a comparison nobody can make would mean
            # re-downloading every legacy entry once.
            store.mark_download("dl4", "complete", now=200)
            self.assertEqual(
                store.reserve_archive(
                    key, candidate, record["id"], now=300, upgrade_height=2160),
                module.RESERVE_ALREADY_PRESENT,
            )

    def test_the_upgrade_probe_runs_only_for_a_subscription_that_asked(self):
        module = subscriptions_module()
        probed = []
        manager = module.SubscriptionManager(
            store=types.SimpleNamespace(
                archive_entry=lambda _key: {
                    "status": "complete", "deliveredHeight": 720,
                },
            ),
            probe=lambda _url: ([], None),
            enqueue=lambda *_args: ("dl", None),
            height_probe=lambda url: probed.append(url) or 1080,
        )
        candidate = {"url": "https://www.youtube.com/watch?v=vid500000000"}
        self.assertEqual(
            manager._upgrade_height({"upgradeIfBetter": False}, "k", candidate), 0)
        self.assertEqual(probed, [], "an opted-out subscription must not probe")
        self.assertEqual(
            manager._upgrade_height({"upgradeIfBetter": True}, "k", candidate),
            1080,
        )
        self.assertEqual(probed, [candidate["url"]])

    def test_the_delivery_reaches_the_download_manager(self):
        queued = []

        class Manager:
            def start_download(self, **kwargs):
                queued.append(kwargs)
                return "dl_sub", None

        subscription = {
            "id": "sub_1", "outputDir": "D:/Feeds/Channel", "format": "mkv",
            "quality": "1080", "outputTemplate": "%(title)s.%(ext)s",
            "audioOnly": False,
        }
        # Drive the real closure the composition root builds.
        manager = Manager()
        with mock.patch.object(ad, "SubscriptionStore"), \
                mock.patch.object(ad, "SubscriptionManager") as built:
            ad.build_subscription_manager(FakeConfig(), manager)
        enqueue_fn = built.call_args.kwargs["enqueue"]
        enqueue_fn(subscription, {"url": "https://x.test/v", "title": "T"}, "k")
        self.assertEqual(queued[0]["fmt"], "mkv")
        self.assertEqual(queued[0]["quality"], "1080")
        self.assertEqual(queued[0]["output_dir"], "D:/Feeds/Channel")
        self.assertEqual(queued[0]["output_template"], "%(title)s.%(ext)s")
        self.assertFalse(queued[0]["audio_only"])
        self.assertTrue(queued[0]["probe_size"])

        # An unconfigured subscription passes None everywhere, which is what
        # keeps a schema-1 record behaving exactly as it did.
        queued.clear()
        enqueue_fn({"id": "sub_2"}, {"url": "https://x.test/v"}, "k")
        for field in ("fmt", "quality", "output_dir", "output_template"):
            self.assertIsNone(queued[0][field], field)


class SubscriptionFilterTests(unittest.TestCase):
    """One evaluator decides for the preview, a manual scan and a scheduled scan."""

    FILTERS = {
        "includeTitleRegex": "tutorial",
        "excludeTitleRegex": r"\bshorts?\b",
        "uploadedAfter": "2026-01-01",
    }
    ENTRIES = [
        {"id": "keep000001a", "title": "Tutorial one", "upload_date": "20260210"},
        {"id": "excl000001a", "title": "Tutorial #shorts", "upload_date": "20260210"},
        {"id": "inc0000001a", "title": "Vlog day", "upload_date": "20260210"},
        {"id": "old0000001a", "title": "Tutorial old", "upload_date": "20251231"},
        {"id": "nodate0001a", "title": "TUTORIAL undated"},
    ]
    EXPECTED_MATCHED = {"Tutorial one", "TUTORIAL undated"}
    EXPECTED_SKIPPED = {
        "Tutorial #shorts": "title-excluded",
        "Vlog day": "title-not-included",
        "Tutorial old": "uploaded-before",
    }

    def _manager(self, tmpdir, queued):
        store = SubscriptionArchiveManagerTests._store(self, tmpdir)
        record, error = store.add_subscription(
            "https://www.youtube.com/@filters", filters=self.FILTERS, now=1000)
        self.assertIsNone(error)

        def enqueue(_subscription, candidate, _key):
            queued.append(candidate["title"])
            return f"dl-{len(queued)}", None

        manager = subscriptions_module().SubscriptionManager(
            store=store,
            probe=lambda _url: ([dict(entry) for entry in self.ENTRIES], None),
            enqueue=enqueue,
        )
        return store, manager, record["id"]

    def test_preview_manual_and_scheduled_scans_make_the_same_decisions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            queued = []
            store, manager, sub_id = self._manager(tmpdir, queued)
            path = Path(tmpdir) / "subscriptions.json"
            before = path.read_text(encoding="utf-8")

            preview, error = manager.preview_scan(sub_id)
            self.assertIsNone(error)
            self.assertEqual(
                {item["title"] for item in preview["matched"]}, self.EXPECTED_MATCHED)
            self.assertEqual(
                {item["title"]: item["reason"] for item in preview["skipped"]},
                self.EXPECTED_SKIPPED,
            )
            # Nothing moved: no queue entry, reservation, archive or schedule.
            self.assertEqual(queued, [])
            self.assertEqual(path.read_text(encoding="utf-8"), before)

            manual = manager.scan_subscription(sub_id, now=2000, manual=True)
            self.assertEqual(set(queued), self.EXPECTED_MATCHED)
            self.assertEqual(manual["skipped"], len(self.EXPECTED_SKIPPED))
            # Filtered items never reached the archive, so they stay open.
            self.assertEqual(len(store.archive_entries()), len(self.EXPECTED_MATCHED))

        with tempfile.TemporaryDirectory() as tmpdir:
            queued = []
            _store, manager, sub_id = self._manager(tmpdir, queued)
            manager.scan_due(now=2000)
            self.assertEqual(set(queued), self.EXPECTED_MATCHED)

    def test_a_preview_counts_only_what_the_scan_would_queue(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            queued = []
            store, manager, sub_id = self._manager(tmpdir, queued)
            manager.scan_subscription(sub_id, now=2000, manual=True)
            path = Path(tmpdir) / "subscriptions.json"
            before = path.read_text(encoding="utf-8")

            def reasons():
                preview, error = manager.preview_scan(sub_id)
                self.assertIsNone(error)
                self.assertEqual(preview["matched"], [])
                return {item["title"]: item["reason"] for item in preview["skipped"]
                        if item["title"] in self.EXPECTED_MATCHED}

            self.assertEqual(set(reasons().values()), {"already-captured"})
            keys = {entry["title"]: key for key, entry in store.archive_entries().items()}
            with store._lock:
                store._data["archive"][keys["Tutorial one"]].update(
                    status="failed", attempts=1, nextRetryAt=time.time() + 3600)
                store._data["archive"][keys["TUTORIAL undated"]].update(
                    status="failed",
                    attempts=subscriptions_module().SUBSCRIPTION_MAX_ARCHIVE_ATTEMPTS)
            self.assertEqual(reasons(), {
                "Tutorial one": "waiting-to-retry", "TUTORIAL undated": "gave-up",
            })
            self.assertEqual(path.read_text(encoding="utf-8"), before)
            self.assertEqual(len(queued), 2, "the preview queued nothing more")

    def test_a_preview_can_try_unsaved_filters_and_refuses_a_bad_pattern(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            _store, manager, sub_id = self._manager(tmpdir, [])
            preview, error = manager.preview_scan(
                sub_id, filters={"includeTitleRegex": "", "uploadedAfter": ""})
            self.assertIsNone(error)
            self.assertEqual(
                {item["title"] for item in preview["matched"]},
                {"Tutorial one", "Vlog day", "Tutorial old", "TUTORIAL undated"},
            )
            _preview, error = manager.preview_scan(
                sub_id, filters={"includeTitleRegex": "[unclosed"})
            self.assertIn("not a valid regular expression", error)

    def test_a_pattern_python_accepted_is_kept_everywhere_and_still_decides(self):
        # Lookarounds, backreferences, scoped flags, (?a) and large repeats
        # were valid before the linear matcher. Refusing them reset a saved
        # exclude to nothing and dropped the filters from every export.
        module = subscriptions_module()
        both = r"(?=.*foo)(?=.*bar)"
        for pattern in (both, r"(\w)\1", r"(?-i:Live)", r"(?a)\w+", r"a{300}", "(?!)"):
            with self.subTest(pattern):
                kept, error = module.sanitize_subscription_filters(
                    {"includeTitleRegex": pattern})
                self.assertIsNone(error)
                self.assertEqual(kept["includeTitleRegex"], pattern)
        self.assertEqual(module.evaluate_subscription_filters(
            {"title": "Bar then Foo"}, {"includeTitleRegex": both}), ("matched", ""))
        self.assertEqual(module.evaluate_subscription_filters(
            {"title": "foo alone"}, {"includeTitleRegex": both}),
            ("skipped", "title-not-included"))
        exported = ad.build_settings_bundle(ad.sanitize_config({}), [dict(
            id="sub_1", url="https://www.youtube.com/@c", title="c", enabled=True,
            intervalMinutes=60, includeTitleRegex=both, excludeTitleRegex=r"(?<!no )shorts",
        )])
        imported, error = ad.read_settings_bundle(json.loads(json.dumps(exported)))
        self.assertIsNone(error)
        self.assertEqual(imported["subscriptions"][0]["filters"]["includeTitleRegex"], both)
        self.assertEqual(
            imported["subscriptions"][0]["filters"]["excludeTitleRegex"], r"(?<!no )shorts")

    def test_title_patterns_are_stored_as_typed(self):
        # The spaces are part of the pattern: " live " skips "Delivery".
        module = subscriptions_module()
        kept, error = module.sanitize_subscription_filters(
            {"includeTitleRegex": " live ", "excludeTitleRegex": "   "})
        self.assertIsNone(error)
        self.assertEqual(kept["includeTitleRegex"], " live ")
        self.assertEqual(kept["excludeTitleRegex"], "")
        self.assertEqual(module.evaluate_subscription_filters(
            {"title": "Delivery day"}, kept), ("skipped", "title-not-included"))
        self.assertEqual(module.evaluate_subscription_filters(
            {"title": "Going live now"}, kept), ("matched", ""))

    def test_a_huge_repeat_of_nothing_compiles_at_once(self):
        # Expanded copy by copy, the first took 2 s, the second about 48
        # minutes and the third never finished, on Flask and GUI threads.
        module = subscriptions_module()
        config_module = sys.modules[module.compile_title_filter.__module__]
        for pattern, title, expected in (
            ("(){3000000}", "anything", True),
            ("(?:){4294967294}", "anything", True),
            ("(?:(?:){4294967294}){4294967294}", "", True),
            (r"(?:\b){0,5}x", "ax", True),
            (r"(?:\b){7}x", "ax", False),
        ):
            # No subTest: the first slow one must end the test, not hang it.
            started = time.perf_counter()
            compiled = module.compile_title_filter(pattern)
            self.assertLess(time.perf_counter() - started, 1.0, pattern)
            self.assertNotIsInstance(
                compiled, config_module._BacktrackingTitleFilter, pattern)
            self.assertIs(compiled.search(title), expected, pattern)

    def test_nested_empty_repeats_compile_at_once_and_decide_like_re(self):
        # a{0} emits nothing, but it was not counted as zero-width, so each
        # level of nesting multiplied the copies walked: three levels took
        # 10 s and four never finished saving a subscription. Python's re
        # walks the same copies at match time (5 s for three levels), so each
        # pattern is checked against an equivalent re can answer at once.
        module = subscriptions_module()
        config_module = sys.modules[module.compile_title_filter.__module__]
        titles = ("", "a", "ab", "b", "xay", "Live xy", "xxy", "aaaa bbbb", "y")
        for pattern, equivalent in (
            ("(?:(?:(?:a{0}){256}){256}){256}", ""),
            ("(?:(?:(?:(?:a{0}){256}){256}){256}){256}", ""),
            ("(?:(?:(?:(?:(?:a{0}){999}){999}){999}){999}){999}b", "b"),
            ("(?:(?:a{0}|b{0}){200}x){2}y", "xxy"),
            ("x(?:(?:(?:a{0})*){99}){99}y", "xy"),
            ("(?:(?:a{0}?){256}b){1,3}", "b"),
        ):
            # No subTest: the first slow one must end the test, not hang it.
            started = time.perf_counter()
            compiled = module.compile_title_filter(pattern)
            self.assertLess(time.perf_counter() - started, 0.5, pattern)
            self.assertIsInstance(compiled, config_module._TitleFilterProgram, pattern)
            for title in titles:
                self.assertIs(
                    compiled.search(title),
                    re.search(equivalent, title, re.IGNORECASE) is not None,
                    (pattern, title),
                )
        # The budget is the product across levels: 16 x 32 copies of a body
        # that emits something can't fit, even though each level does, and
        # the emitter says so before expanding a single copy.
        self.assertIsInstance(
            module.compile_title_filter("(?:(?:ab){16}){32}"),
            config_module._BacktrackingTitleFilter,
        )
        program = []
        with self.assertRaises(config_module._LinearUnsupported):
            config_module._emit_title_filter(
                re._parser.parse("(?:(?:ab){16}){32}", re.IGNORECASE), program)
        self.assertEqual(program, [])
        # Sibling repeats add up rather than multiply: 202 instructions fit.
        self.assertIsInstance(
            module.compile_title_filter("a{200}b{2}"), config_module._TitleFilterProgram)

    def test_a_backtracking_pattern_runs_out_of_time_closed(self):
        module = subscriptions_module()
        # Python's re needs minutes here, and the lookahead keeps it off the
        # linear matcher. Skipped, never queued, and well inside the bound.
        slow = r"(?=x|)^(\w+\s?)*$"
        started = time.perf_counter()
        config_module = sys.modules[module.compile_title_filter.__module__]
        with mock.patch.object(config_module, "TITLE_FILTER_TIME_BUDGET_SECONDS", 0.5):
            for field, title in (("includeTitleRegex", "a" * 40 + "!"),
                                 ("excludeTitleRegex", "b" * 40 + "!")):
                with self.subTest(field):
                    self.assertEqual(
                        module.evaluate_subscription_filters({"title": title}, {field: slow}),
                        ("skipped", "filter-timeout"),
                    )
            # The worker restarts after a kill and answers the next title.
            self.assertEqual(module.evaluate_subscription_filters(
                {"title": "word word"}, {"includeTitleRegex": slow}), ("matched", ""))
        self.assertLess(time.perf_counter() - started, 120)

    def test_repeated_timeouts_fail_fast_until_the_cooldown_ends(self):
        # Each timeout killed and respawned the worker, so a pattern that ran
        # out of time on most titles cost a second plus a spawn per title,
        # under the lock previews also wait on.
        module = subscriptions_module()
        config_module = sys.modules[module.compile_title_filter.__module__]
        timeout = config_module.TitleFilterTimeout

        class SilentConn:
            def send(self, _item):
                pass

            def poll(self, _budget):
                return False

        class AnsweringConn(SilentConn):
            def poll(self, _budget):
                return True

            def recv(self):
                return ("ok", True)

        now = [1000.0]
        worker = config_module._TitleFilterWorker(clock=lambda: now[0])
        conn = [SilentConn()]
        starts = []

        def connection():
            starts.append(1)
            return conn[0]

        with mock.patch.object(worker, "_connection", side_effect=connection):
            for title in ("a", "b"):
                with self.assertRaises(timeout):
                    worker.search("slow", title, 1.0)
            # An answer in between starts the count again.
            conn[0] = AnsweringConn()
            self.assertTrue(worker.search("slow", "c", 1.0))
            conn[0] = SilentConn()
            for title in ("d", "e", "f"):
                with self.assertRaises(timeout):
                    worker.search("slow", title, 1.0)
            self.assertEqual(len(starts), 6)
            # Three in a row: later titles fail fast and never reach the worker.
            for title in ("g", "h", "i", "j", "k"):
                with self.assertRaises(timeout):
                    worker.search("slow", title, 1.0)
            self.assertEqual(len(starts), 6)
            # Even while another title holds the worker.
            outcome = []

            def blocked_search():
                try:
                    worker.search("slow", "g", 1.0)
                except timeout:
                    outcome.append("filter-timeout")

            with worker._lock:
                thread = threading.Thread(target=blocked_search, daemon=True)
                thread.start()
                thread.join(5)
                answered = list(outcome)
            thread.join(5)
            self.assertEqual(answered, ["filter-timeout"])
            self.assertEqual(len(starts), 6)
            # Another pattern still runs.
            conn[0] = AnsweringConn()
            self.assertTrue(worker.search("other", "a", 1.0))
            self.assertEqual(len(starts), 7)
            # Once the cooldown ends, the pattern is tried for real again.
            now[0] += config_module._TITLE_FILTER_COOLDOWN_SECONDS
            self.assertTrue(worker.search("slow", "g", 1.0))
            self.assertEqual(len(starts), 8)

    def test_titles_after_three_slow_ones_are_still_decided_next_scan(self):
        # A channel lists its videos in the same order every scan. Three slow
        # titles near the top tripped the cooldown every time, so nothing
        # after them was ever decided.
        module = subscriptions_module()
        config_module = sys.modules[module.compile_title_filter.__module__]
        timeout = config_module.TitleFilterTimeout
        slow = {"one", "two", "three"}
        listing = ("one", "two", "three", "four", "five")
        sent = []

        class Conn:
            title = None

            def send(self, item):
                self.title = item[1]
                sent.append(self.title)

            def poll(self, _budget):
                return self.title not in slow

            def recv(self):
                return ("ok", True)

        now = [1000.0]
        worker = config_module._TitleFilterWorker(clock=lambda: now[0])

        def scan():
            decided = []
            for title in listing:
                try:
                    worker.search("pattern", title, 1.0)
                except timeout:
                    continue
                decided.append(title)
            return decided

        with mock.patch.object(worker, "_connection", side_effect=Conn):
            self.assertEqual(scan(), [])
            self.assertEqual(sent, ["one", "two", "three"])
            # Next scan: the known slow titles fail fast without counting
            # again, so the rest are decided.
            now[0] += config_module._TITLE_FILTER_COOLDOWN_SECONDS
            sent.clear()
            self.assertEqual(scan(), ["four", "five"])
            self.assertEqual(sent, ["four", "five"])
            # A day on, each slow title gets one real try, and those repeat
            # timeouts still don't hold up the rest.
            now[0] += config_module._TITLE_FILTER_SLOW_RETRY_SECONDS
            sent.clear()
            self.assertEqual(scan(), ["four", "five"])
            self.assertEqual(sent, list(listing))

    def test_a_worker_that_cannot_start_is_not_retried_on_every_title(self):
        # A start that hangs costs up to a minute; paying it per title made a
        # scan of a long channel take an hour.
        module = subscriptions_module()
        config_module = sys.modules[module.compile_title_filter.__module__]
        now = [1000.0]
        worker = config_module._TitleFilterWorker(clock=lambda: now[0])
        starts = []
        with mock.patch.object(worker, "_connection", side_effect=lambda: starts.append(1)):
            for pattern in ("one", "two", "three"):
                with self.assertRaises(config_module.TitleFilterTimeout):
                    worker.search(pattern, "title", 1.0)
            self.assertEqual(len(starts), 1)
            now[0] += config_module._TITLE_FILTER_COOLDOWN_SECONDS
            with self.assertRaises(config_module.TitleFilterTimeout):
                worker.search("one", "title", 1.0)
            self.assertEqual(len(starts), 2)

    @unittest.skipUnless(sys.platform == "win32", "Job objects are Windows only")
    def test_the_worker_dies_with_the_app(self):
        # Left running, a worker stuck in re.search kept burning a core and,
        # in the frozen build, kept AstraDownloader.exe locked against the
        # self-update. A kill-on-close job ends it with this process.
        import ctypes
        from ctypes import wintypes

        module = subscriptions_module()
        config_module = sys.modules[module.compile_title_filter.__module__]
        worker = config_module._TitleFilterWorker()
        try:
            self.assertTrue(worker.search(r"(?=a)a", "a", 30.0))
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.OpenProcess.restype = ctypes.c_void_p
            kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            kernel32.IsProcessInJob.argtypes = [
                ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL)]
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.QueryInformationJobObject.argtypes = [
                ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
            # A None job would match any job the worker happens to be in.
            job = config_module._title_filter_job
            self.assertIsNotNone(job)
            limits = config_module._JobExtendedLimits()
            self.assertTrue(kernel32.QueryInformationJobObject(
                job, 9, ctypes.byref(limits), ctypes.sizeof(limits), None))
            self.assertTrue(limits.BasicLimitInformation.LimitFlags & 0x2000,
                            "the job does not kill its members when it closes")
            handle = kernel32.OpenProcess(0x1000, False, worker._process.pid)
            self.assertTrue(handle)
            inside = wintypes.BOOL(False)
            try:
                self.assertTrue(kernel32.IsProcessInJob(
                    handle, job, ctypes.byref(inside)))
            finally:
                kernel32.CloseHandle(handle)
            self.assertTrue(inside.value, "the worker is not in the kill-on-close job")
        finally:
            worker._stop()

    def test_a_backtracking_pattern_cannot_stall_the_scan_thread(self):
        module = subscriptions_module()
        nested = {"includeTitleRegex": r"^(\w+\s?)*$"}
        # re.search takes about five seconds on this title, doubling with
        # each extra character. The title is the uploader's to choose.
        started = time.perf_counter()
        decision = module.evaluate_subscription_filters({"title": "a" * 28 + "!"}, nested)
        self.assertLess(time.perf_counter() - started, 1.0)
        self.assertEqual(decision, ("skipped", "title-not-included"))
        self.assertEqual(
            module.evaluate_subscription_filters({"title": "Part 12 tutorial"}, nested),
            ("matched", ""),
        )


if __name__ == "__main__":
    unittest.main()
