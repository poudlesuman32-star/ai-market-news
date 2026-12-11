from pathlib import Path
import unittest


class R9PreviewWorkflowIdentityTests(unittest.TestCase):
    """The automated publication identifies its workflow_run source by the run's API `name`.

    GitHub reports a run's `name` as its run-name when one is set, so the preview's run-name
    must equal its workflow name. A different run-name ("Live public news preview #N") made
    every automated publication fail its source identity check.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.preview = Path('.github/workflows/collect-public-news-live.yml').read_text(encoding='utf-8')
        cls.publisher = Path('.github/workflows/ppi-r9-automated-publication.yml').read_text(encoding='utf-8')

    def test_runtime_identity_matches_canonical_workflow_name(self) -> None:
        canonical = 'PPI public news live primary-source preview'
        lines = self.preview.splitlines()
        self.assertEqual(lines[0], f'name: {canonical}')
        self.assertEqual(lines[1], f'run-name: {canonical}')
        self.assertNotIn('run-name: Live public news preview', self.preview)

    def test_publication_still_binds_the_same_canonical_source_identity(self) -> None:
        workflow_run_block = self.publisher.split('workflow_run:', 1)[1].split('workflow_dispatch:', 1)[0]
        self.assertIn('PPI public news live primary-source preview', workflow_run_block)
        self.assertIn("assert source['name'] == 'PPI public news live primary-source preview'", self.publisher)
        self.assertIn('"PPI public news live primary-source preview")', self.publisher)


if __name__ == '__main__':
    unittest.main()
