"""One process-global OpenSees domain; separate processes still run independently."""

from threading import Lock

DOMAIN_LOCK = Lock()
