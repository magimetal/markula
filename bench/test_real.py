"""Run with python3 bench/test_real.py. No snapshots, browser or CLI runs."""
import tempfile
import unittest
from pathlib import Path

import real


def scores(md, target):
    return real.score(md, {}, ['', '', '', '', '', 'prose', target], 0)


class Verification(unittest.TestCase):
    def test_equivalent_destinations(self):
        target = '../library/argparse.html#module-argparse'
        for link in [f'[`argparse`]({target} "Command-line options")',
                     f"[API](<{target}> 'Library')", f'[API][doc]\n\n[doc]: {target}']:
            with self.subTest(link=link):
                self.assertEqual(scores(link, target)['link'], 1)

    def test_internal_target_must_exist(self):
        link = '[Next](#part_2)'
        missing = scores(link + '\n\n## Second section', '#part_2')
        self.assertEqual(missing['link'], 1)
        self.assertEqual(missing['navigation'], 0)
        self.assertEqual(scores(link + '\n\n<a id="part_2"></a>', '#part_2')['navigation'], 1)
        self.assertEqual(scores(link + '\n\n`<a id="part_2"></a>`', '#part_2')['navigation'], 0)
        self.assertEqual(scores('`' + link + '`', '#part_2')['link'], 0)

    def test_batch_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('first', 'second'):
                with real.review_batch(root, name) as staging:
                    (staging/'review-a.html').write_text(name)
                    (staging/'key.json').write_text('{}')
            with self.assertRaises(KeyboardInterrupt):
                with real.review_batch(root, 'partial') as staging:
                    (staging/'review-a.html').write_text('interrupted')
                    raise KeyboardInterrupt
            self.assertEqual(sorted(p.name for p in root.iterdir()), ['first', 'second'])
            self.assertEqual((root/'first/review-a.html').read_text(), 'first')
            self.assertTrue((root/'first/key.json').exists())


if __name__ == '__main__':
    unittest.main()
