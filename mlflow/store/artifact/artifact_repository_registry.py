import importlib
import warnings

from mlflow.exceptions import MlflowException
from mlflow.store.artifact.artifact_repo import ArtifactRepository
from mlflow.utils.plugins import get_entry_points
from mlflow.utils.uri import get_uri_scheme, is_uc_volumes_uri
from mlflow.utils.workspace_context import get_request_workspace


def _lazy_class(module_path, class_name):
    """Return a callable that lazily imports and instantiates an artifact repo class."""

    def factory(artifact_uri, tracking_uri=None, registry_uri=None):
        mod = importlib.import_module(module_path)
        cls = getattr(mod, class_name)
        return cls(artifact_uri, tracking_uri=tracking_uri, registry_uri=registry_uri)

    return factory


class ArtifactRepositoryRegistry:
    """Scheme-based registry for artifact repository implementations

    This class allows the registration of a function or class to provide an implementation for a
    given scheme of `artifact_uri` through the `register` method. Implementations declared though
    the entrypoints `mlflow.artifact_repository` group can be automatically registered through the
    `register_entrypoints` method.

    When instantiating an artifact repository through the `get_artifact_repository` method, the
    scheme of the artifact URI provided will be used to select which implementation to instantiate,
    which will be called with same arguments passed to the `get_artifact_repository` method.
    """

    def __init__(self):
        self._registry = {}

    def register(self, scheme, repository):
        """Register artifact repositories provided by other packages"""
        self._registry[scheme] = repository

    def register_entrypoints(self):
        # Register artifact repositories provided by other packages
        for entrypoint in get_entry_points("mlflow.artifact_repository"):
            try:
                self.register(entrypoint.name, entrypoint.load())
            except (AttributeError, ImportError) as exc:
                warnings.warn(
                    'Failure attempting to register artifact repository for scheme "{}": {}'.format(
                        entrypoint.name, str(exc)
                    ),
                    stacklevel=2,
                )

    def get_artifact_repository(
        self, artifact_uri: str, tracking_uri: str | None = None, registry_uri: str | None = None
    ) -> ArtifactRepository:
        """
        Get an artifact repository from the registry based on the scheme of artifact_uri

        Args:
            artifact_uri: The artifact store URI. This URI is used to select which artifact
                repository implementation to instantiate and is passed to the constructor of the
                implementation.
            tracking_uri: The tracking URI. This URI is passed to the constructor of the
                implementation.
            registry_uri: The registry URI. This URI is passed to the constructor of the
                implementation.

        Returns:
            An instance of `mlflow.store.ArtifactRepository` that fulfills the artifact URI
            requirements.
        """
        scheme = get_uri_scheme(artifact_uri)
        repository = self._registry.get(scheme)
        if repository is None:
            raise MlflowException(
                f"Could not find a registered artifact repository for: {artifact_uri}. "
                f"Currently registered schemes are: {list(self._registry.keys())}"
            )
        repository_instance = repository(
            artifact_uri, tracking_uri=tracking_uri, registry_uri=registry_uri
        )

        workspace_name = get_request_workspace()
        if workspace_name and hasattr(repository_instance, "for_workspace"):
            repository_instance = repository_instance.for_workspace(workspace_name)

        return repository_instance

    def get_registered_artifact_repositories(self):
        """
        Get all registered artifact repositories.

        Returns:
            A dictionary mapping string artifact URI schemes to artifact repositories.
        """
        return self._registry


def _dbfs_artifact_repo_factory(
    artifact_uri: str, tracking_uri: str | None = None, registry_uri: str | None = None
) -> ArtifactRepository:
    from mlflow.store.artifact.dbfs_artifact_repo import dbfs_artifact_repo_factory
    from mlflow.store.artifact.uc_volume_artifact_repo import uc_volume_artifact_repo_factory

    return (
        uc_volume_artifact_repo_factory(artifact_uri, tracking_uri, registry_uri)
        if is_uc_volumes_uri(artifact_uri)
        else dbfs_artifact_repo_factory(artifact_uri, tracking_uri, registry_uri)
    )


_artifact_repository_registry = ArtifactRepositoryRegistry()

_artifact_repository_registry.register("", _lazy_class("mlflow.store.artifact.local_artifact_repo", "LocalArtifactRepository"))
_artifact_repository_registry.register("file", _lazy_class("mlflow.store.artifact.local_artifact_repo", "LocalArtifactRepository"))
_artifact_repository_registry.register("s3", _lazy_class("mlflow.store.artifact.s3_artifact_repo", "S3ArtifactRepository"))
_artifact_repository_registry.register("r2", _lazy_class("mlflow.store.artifact.r2_artifact_repo", "R2ArtifactRepository"))
_artifact_repository_registry.register("b2", _lazy_class("mlflow.store.artifact.b2_artifact_repo", "B2ArtifactRepository"))
_artifact_repository_registry.register("gs", _lazy_class("mlflow.store.artifact.gcs_artifact_repo", "GCSArtifactRepository"))
_artifact_repository_registry.register("wasbs", _lazy_class("mlflow.store.artifact.azure_blob_artifact_repo", "AzureBlobArtifactRepository"))
_artifact_repository_registry.register("ftp", _lazy_class("mlflow.store.artifact.ftp_artifact_repo", "FTPArtifactRepository"))
_artifact_repository_registry.register("sftp", _lazy_class("mlflow.store.artifact.sftp_artifact_repo", "SFTPArtifactRepository"))
_artifact_repository_registry.register("dbfs", _dbfs_artifact_repo_factory)
_artifact_repository_registry.register("hdfs", _lazy_class("mlflow.store.artifact.hdfs_artifact_repo", "HdfsArtifactRepository"))
_artifact_repository_registry.register("viewfs", _lazy_class("mlflow.store.artifact.hdfs_artifact_repo", "HdfsArtifactRepository"))
_artifact_repository_registry.register("runs", _lazy_class("mlflow.store.artifact.runs_artifact_repo", "RunsArtifactRepository"))
_artifact_repository_registry.register("models", _lazy_class("mlflow.store.artifact.models_artifact_repo", "ModelsArtifactRepository"))
for scheme in ["http", "https"]:
    _artifact_repository_registry.register(scheme, _lazy_class("mlflow.store.artifact.http_artifact_repo", "HttpArtifactRepository"))
_artifact_repository_registry.register("mlflow-artifacts", _lazy_class("mlflow.store.artifact.mlflow_artifacts_repo", "MlflowArtifactsRepository"))
_artifact_repository_registry.register("abfss", _lazy_class("mlflow.store.artifact.azure_data_lake_artifact_repo", "AzureDataLakeArtifactRepository"))

_artifact_repository_registry.register_entrypoints()


def get_artifact_repository(
    artifact_uri: str, tracking_uri: str | None = None, registry_uri: str | None = None
) -> ArtifactRepository:
    """
    Get an artifact repository from the registry based on the scheme of artifact_uri

    Args:
        artifact_uri: The artifact store URI. This URI is used to select which artifact
            repository implementation to instantiate and is passed to the constructor of the
            implementation.
        tracking_uri: The tracking URI. This URI is passed to the constructor of the
            implementation.
        registry_uri: The registry URI. This URI is passed to the constructor of the
            implementation.

    Returns:
        An instance of `mlflow.store.ArtifactRepository` that fulfills the artifact URI
        requirements.
    """
    return _artifact_repository_registry.get_artifact_repository(
        artifact_uri, tracking_uri, registry_uri
    )


def get_registered_artifact_repositories() -> dict[str, ArtifactRepository]:
    """
    Get all registered artifact repositories.

    Returns:
        A dictionary mapping string artifact URI schemes to artifact repositories.
    """
    return _artifact_repository_registry.get_registered_artifact_repositories()
