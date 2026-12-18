from dataclasses import dataclass


@dataclass(frozen=True)
class TenantContext:
    organization_id: int
    user_id: int
    membership_role: str
