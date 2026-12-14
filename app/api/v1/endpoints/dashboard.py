"""Role-specific dashboard endpoints. All values are database-driven."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.database.session import get_db
from app.models.user import User, UserRole
from app.schemas.dashboard import AdminDashboard, AgentDashboard, CustomerDashboard
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/admin", response_model=AdminDashboard, summary="System-wide statistics (admin only)")
def admin_dashboard(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AdminDashboard:
    return DashboardService(db).admin_dashboard()


@router.get("/agent", response_model=AgentDashboard, summary="Statistics for the current agent")
def agent_dashboard(
    current_user: User = Depends(require_roles(UserRole.AGENT)),
    db: Session = Depends(get_db),
) -> AgentDashboard:
    return DashboardService(db).agent_dashboard(current_user)


@router.get(
    "/customer",
    response_model=CustomerDashboard,
    summary="Statistics for the current customer",
)
def customer_dashboard(
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
) -> CustomerDashboard:
    return DashboardService(db).customer_dashboard(current_user)
