"""
MLflow AI Gateway - A unified proxy for LLM providers.
"""

import contextlib

from mlflow.version import VERSION

__version__ = VERSION

from mlflow.environment_variables import MLFLOW_CONFIGURE_LOGGING
from mlflow.exceptions import MlflowException
from mlflow.utils.logging_utils import (
    _configure_mlflow_loggers,
    _install_sensitive_query_param_filter,
)

_install_sensitive_query_param_filter()

if MLFLOW_CONFIGURE_LOGGING.get() is True:
    _configure_mlflow_loggers(root_module_name=__name__)

__all__ = [
    "MlflowException",
]

# `mlflow.gateway` depends on optional dependencies such as pydantic, psutil, and has version
# restrictions for dependencies. Importing this module fails if they are not installed or
# if invalid versions of these required packages are installed.
with contextlib.suppress(Exception):
    from mlflow import gateway  # noqa: F401

    __all__.append("gateway")

# Expose tracking fluent API needed by tests and downstream code
from mlflow.tracking.fluent import (
    active_run,
    create_experiment,
    end_run,
    flush_trace_async_logging,
    get_experiment_by_name,
    last_active_run,
    set_experiment,
    start_run,
)
from mlflow.tracking._tracking_service.utils import (
    get_tracking_uri,
    set_tracking_uri,
)

__all__ += ["active_run", "create_experiment", "end_run", "get_experiment_by_name", "last_active_run", "set_experiment", "start_run"]

# Expose tracing fluent API
from mlflow.tracing.fluent import (
    get_current_active_span,
    get_last_active_trace_id,
    get_trace,
    start_span,
    start_span_no_context,
    trace,
    update_current_trace,
)

__all__ += ["get_current_active_span", "get_last_active_trace_id", "get_trace", "start_span", "start_span_no_context", "trace", "update_current_trace"]

from mlflow.telemetry import set_telemetry_client

set_telemetry_client()
