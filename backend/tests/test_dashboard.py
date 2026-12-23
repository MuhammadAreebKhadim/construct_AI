"""
Dashboard endpoint tests.
"""
import pytest
from datetime import date
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.construction_site import ConstructionSite, SiteStatus
from app.models.inspection import Inspection, InspectionStatus
from app.models.user import User


@pytest.fixture
def populate_test_data(db: Session, test_user: User):
    """Populate database with test data for dashboard."""
    # Create sites
    sites = []
    for i in range(3):
        site = ConstructionSite(
            name=f"Dashboard Test Site {i+1}",
            location=f"{i+1}00 Test St, City",
            status=SiteStatus.ACTIVE,
            start_date=date.today(),
            site_manager_id=test_user.id
        )
        db.add(site)
        sites.append(site)
    
    db.commit()
    
    # Create inspections
    for i, site in enumerate(sites):
        inspection = Inspection(
            site_id=site.id,
            inspector_id=test_user.id,
            title=f"Dashboard Test Inspection {i+1}",
            description=f"Test inspection for site {i+1}",
            inspection_date=date.today(),
            status=InspectionStatus.SCHEDULED
        )
        db.add(inspection)
    
    db.commit()
    
    return {"sites": sites, "user": test_user}


@pytest.mark.database
class TestDashboard:
    """Test dashboard endpoints."""
    
    def test_dashboard_stats_authenticated(self, client: TestClient, auth_headers: dict, populate_test_data):
        """Test getting dashboard statistics."""
        response = client.get("/api/v1/dashboard/stats", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check that stats are present and not zero
        assert "total_sites" in data
        assert "total_inspections" in data
        assert data["total_sites"] >= 3
        assert data["total_inspections"] >= 3
    
    def test_dashboard_stats_unauthenticated(self, client: TestClient):
        """Test dashboard without authentication."""
        response = client.get("/api/v1/dashboard/stats")
        
        assert response.status_code == 401
    
    def test_recent_inspections(self, client: TestClient, auth_headers: dict, populate_test_data):
        """Test getting recent inspections."""
        response = client.get("/api/v1/dashboard/recent-inspections", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) >= 3
        
        # Verify inspection structure
        if len(data) > 0:
            inspection = data[0]
            assert "id" in inspection
            assert "title" in inspection
            assert "status" in inspection
    
    def test_dashboard_data_not_hardcoded(self, client: TestClient, auth_headers: dict, test_user: User, db: Session):
        """Test that dashboard data comes from database, not hardcoded values."""
        # Get initial count
        response1 = client.get("/api/v1/dashboard/stats", headers=auth_headers)
        initial_sites = response1.json()["total_sites"]
        
        # Add a new site
        new_site = ConstructionSite(
            name="Dynamic Test Site",
            location="999 Dynamic St, City",
            status=SiteStatus.ACTIVE,
            start_date=date.today(),
            site_manager_id=test_user.id
        )
        db.add(new_site)
        db.commit()
        
        # Get updated count
        response2 = client.get("/api/v1/dashboard/stats", headers=auth_headers)
        updated_sites = response2.json()["total_sites"]
        
        # Count should have increased
        assert updated_sites == initial_sites + 1
