from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateDatasetStorage(FileSystemStorage):
    @property
    def base_location(self):
        return Path(settings.PRIVATE_DATA_ROOT)

    @property
    def location(self):
        return str(self.base_location)

    def url(self, name):
        raise ValueError("Dataset files are private and require an authenticated download.")


private_dataset_storage = PrivateDatasetStorage()
