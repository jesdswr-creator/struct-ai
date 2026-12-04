"""Complete foundation design is unimplemented; bounded pad subchecks use engine_service."""

from typing import Never


def design_footing(*args: object, **kwargs: object) -> Never:
    """Refuse complete design; the separate square-pad service is explicitly limited."""
    raise NotImplementedError(
        "Complete footing design is outside v1; no complete foundation design has been produced. "
        "engine_service.calculate_footing supplies only bounded axial square-pad subchecks; "
        "column connection, settlement and other foundation systems remain unimplemented."
    )
