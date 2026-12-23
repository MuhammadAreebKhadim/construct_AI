"""
Construction sites endpoint tests.
"""
import pytest
from datetime import date
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.construction_site import ConstructionSite, SiteStatus
from app.models.user import User


@pytest.fixture
def test_site(db: Session, test_user: User) -> ConstructionSite:
    """Create a test construction site."""
    site = ConstructionSite(
        name="Test Construction Site",
        location="123 Test Street, Test City",
        status=SiteStatus.ACTIVE,
        start_date=date.today(),
        site_manager_id=test_user.id
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return site


@pytest.mark.database
class TestConstructionSites:
    """Test construction site endpoints."""
    
    def test_list_sites_authenticated(self, client: TestClient, auth_headers: dict, test_site: ConstructionSite):
        """Test listing sites with authentication."""
        response = client.get("/api/v1/sites/", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        # API returns {sites: [...], total: N}
        assert "sites" in data
        assert isinstance(data["sites"], list)
        assert len(data["sites"]) >= 1
    
    def test_list_sites_unauthenticated(self, client: TestClient):
        """Test listing sites without authentication."""
        response = client.get("/api/v1/sites/")
        
        assert response.status_code == 401
    
    def test_create_site(self, client: TestClient, admin_headers: dict):
        """Test creating a new site."""
        site_data = {
            "name": "New Test Site",
            "location": "456 New Street, Test City",
            "status": "active",
            "start_date": date.today().isoformat()
        }
        
        response = client.post("/api/v1/sites/", json=site_data, headers=admin_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "New Test Site"
        assert data["location"] == "456 New Street, Test City"
        assert "id" in data
    
    def test_create_site_missing_required_field(self, client: TestClient, admin_headers: dict):
        """Test creating site with missing required field."""
        site_data = {
            "location": "456 New Street",
            "status": "active"
        }
        
        response = client.post("/api/v1/sites/", json=site_data, headers=admin_headers)
        
        assert response.status_code == 422
    
    def test_get_site_by_id(self, client: TestClient, auth_headers: dict, test_site: ConstructionSite):
        """Test retrieving a site by ID."""
        response = client.get(f"/api/v1/sites/{test_site.id}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_site.id
        assert data["name"] == "Test Construction Site"
    
    def test_get_site_invalid_id(self, client: TestClient, auth_headers: dict):
        """Test retrieving site with invalid ID."""
        response = client.get("/api/v1/sites/99999", headers=auth_headers)
        
        assert response.status_code == 404
    
    def test_update_site(self, client: TestClient, admin_headers: dict, test_site: ConstructionSite):
        """Test updating a site."""
        update_data = {
            "name": "Updated Site Name",
            "location": "Updated Location",
            "status": "active"
        }
        
        response = client.put(f"/api/v1/sites/{test_site.id}", json=update_data, headers=admin_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Site Name"
        assert data["location"] == "Updated Location"
    
    def test_delete_site(self, client: TestClient, admin_headers: dict, test_site: ConstructionSite):
        """Test deleting a site."""
        site_id = test_site.id
        response = client.delete(f"/api/v1/sites/{site_id}", headers=admin_headers)
        
        assert response.status_code in [200, 204]
        
        # Verify site is deleted
        get_response = client.get(f"/api/v1/sites/{site_id}", headers=admin_headers)
        assert get_response.status_code == 404
