import copy
import tempfile

from django.conf import settings
from django.test.runner import DiscoverRunner
from django.test.utils import override_settings


class IsolatedMediaTestRunner(DiscoverRunner):
    """Keep test-generated uploads out of the development media directory."""

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        self._test_media = tempfile.TemporaryDirectory(prefix="unimass-test-media-")
        storages = copy.deepcopy(settings.STORAGES)
        storages["default"] = {"BACKEND": "django.core.files.storage.FileSystemStorage"}
        self._storage_override = override_settings(
            MEDIA_ROOT=self._test_media.name,
            STORAGES=storages,
        )
        self._storage_override.enable()

    def teardown_test_environment(self, **kwargs):
        self._storage_override.disable()
        self._test_media.cleanup()
        super().teardown_test_environment(**kwargs)
