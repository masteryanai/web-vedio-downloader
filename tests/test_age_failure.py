import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import age_media
import download_tasks as tasks
from download_queue import DownloadQueue, Job


class AgeFailureTest(unittest.TestCase):
    def test_not_any_intro(self):
        clip = 'https://kjjsaas-sh.oss-cn-shanghai.aliyuncs.com/u/3401405881/20240818-936952-fc31b16575e80a7562cdb1f81a39c6b0.mp4'
        self.assertTrue(age_media._failure_clip(dict(url=clip+'?token=test', duration=3.088005)))
        self.assertFalse(age_media._failure_clip(dict(url=clip, duration=90)))
        self.assertFalse(age_media._failure_clip(dict(url=clip+'intro', duration=3.088005)))

    def test_worker_and_retry(self):
        url = 'https://www.agedm.io/play/123/1/7'
        page = Mock()
        page.content.return_value = ''.join(f'<a href="/play/{part}">集</a>'
                                            for part in ['123/1/7','123/2/7','123/3/8','124/4/7'])
        error = age_media._line_error(page, url, '返回了视频加载失败提示片')
        self.assertEqual(error.age_routes, ['2'])
        with tempfile.TemporaryDirectory() as root, patch('download_tasks.directory', return_value=Path(root)):
            info = dict(url=url, site='AGE动漫', title='demo', formats=[dict(id='source')])
            key = tasks.create(info, 'source', root)['id']
            with patch('engine.inspect_video', side_effect=error), patch('diagnostics.exception'):
                Job(key, None, [], threading.Event()).run()
            task = tasks.load(key)
            self.assertEqual(task['age_routes'], ['2'])
            self.assertIn('提示片', task['stage'])
            queue = DownloadQueue()
            queue.payloads[key] = (info, 0)
            with self.assertRaises(ValueError):
                queue.enqueue(key, [], age_line='3')
            cache = tasks.work_path(task)
            cache.mkdir()
            with self.assertRaises(ValueError):
                queue.enqueue(key, [], age_line='2')
            self.assertEqual(tasks.load(key)['url'], url)
            cache.rmdir()
            with patch('media_library.Catalogue') as store, patch('download_queue.QTimer'):
                store.return_value.read.return_value = dict(episodes=[], works=[], libraries=[])
                self.assertTrue(queue.enqueue(key, [], age_line='2'))
            self.assertNotIn(key, queue.payloads)
            self.assertNotIn('age_routes', tasks.load(key))
            self.assertEqual(tasks.load(key)['url'], 'https://www.agedm.io/play/123/2/7')
