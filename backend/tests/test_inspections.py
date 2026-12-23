"""
Inspection endpoint tests.
"""
import pytest
from datetime import date
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.inspection import Inspection, InspectionStatus
from app.models.construction_site import ConstructionSite, SiteStatus
from app.models.user import User


@pytest.fixture
def test_site(db: Session, test_user: User) -> ConstructionSite:
    """Create a test construction site."""
    site = ConstructionSite(
        name="Test Site for Inspections",
        location="123 Test Street, Test City",
        status=SiteStatus.ACTIVE,
        start_date=date.today(),
        site_manager_id=test_user.id
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return site


@pytest.fixture
def test_inspection(db: Session, test_site: ConstructionSite, test_user: User) -> Inspection:
    """Create a test inspection."""
    inspection = Inspection(
        site_id=test_site.id,
        inspector_id=test_user.id,
        title="Test Inspection",
        description="Test inspection description",
        inspection_date=date.today(),
        status=InspectionStatus.SCHEDULED
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)
    return inspection


@pytest.mark.database
class TestInspections:
    """Test inspection endpoints."""
    
    def test_list_inspections(self, client: TestClient, auth_headers: dict, test_inspection: Inspection):
        """Test listing inspections."""
        response = client.get("/api/v1/inspections/", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        # API returns {inspections: [...], total: N}
        assert "inspections" in data
        assert isinstance(data["inspections"], list)
        assert len(data["inspections"]) >= 1
    
    def test_create_inspection(self, client: TestClient, auth_headers: dict, test_site: ConstructionSite):
        """Test creating a new inspection."""
        inspection_data = {
            "site_id": test_site.id,
            "title": "New Test Inspection",
            "description": "This is a test inspection",
            "inspection_date": date.today().isoformat(),
            "status": "scheduled"
        }
        
        response = client.post("/api/v1/inspections/", json=inspection_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "New Test Inspection"
        assert data["description"] == "This is a test inspection"
        assert "id" in data
    
    def test_create_inspection_missing_title(self, client: TestClient, auth_headers: dict, test_site: ConstructionSite):
        """Test creating inspection without required title."""
        inspection_data = {
            "site_id": test_site.id,
            "inspection_date": date.today().isoformat(),
            "status": "scheduled"
        }
        
        response = client.post("/api/v1/inspections/", json=inspection_data, headers=auth_headers)
        
        assert response.status_code == 422
    
    def test_get_inspection_by_id(self, client: TestClient, auth_headers: dict, test_inspection: Inspection):
        """Test retrieving inspection by ID."""
        response = client.get(f"/api/v1/inspections/{test_inspection.id}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_inspection.id
        assert data["title"] == "Test Inspection"
        assert data["description"] == "Test inspection description"
    
    def test_get_inspection_invalid_id(self, client: TestClient, auth_headers: dict):
        """Test retrieving inspection with invalid ID."""
        response = client.get("/api/v1/inspections/99999", headers=auth_headers)
        
        assert response.status_code == 404
    
    def test_update_inspection(self, client: TestClient, auth_headers: dict, test_inspection: Inspection, test_site: ConstructionSite):
        """Test updating an inspection."""
        update_data = {
            "site_id": test_site.id,
            "title": "Updated Inspection Title",
            "description": "Updated description",
            "status": "completed"
        }
        
        response = client.put(f"/api/v1/inspections/{test_inspection.id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Inspection Title"
        assert data["description"] == "Updated description"
        assert data["status"] == "completed"
    
    def test_update_inspection_status_only(self, client: TestClient, auth_headers: dict, test_inspection: Inspection):
        """Test updating only inspection status."""
        update_data = {
            "status": "in_progress"
        }
        
        response = client.put(f"/api/v1/inspections/{test_inspection.id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        assert data["title"] == "Test Inspection"  # Title unchanged
    
    def test_delete_inspection(self, client: TestClient, auth_headers: dict, test_inspection: Inspection):
        """Test deleting an inspection."""
        inspection_id = test_inspection.id
        response = client.delete(f"/api/v1/inspections/{inspection_id}", headers=auth_headers)
        
        assert response.status_code in [200, 204]
        
        # Verify inspection is deleted
        get_response = client.get(f"/api/v1/inspections/{inspection_id}", headers=auth_headers)
        assert get_response.status_code == 404
    
    def test_inspection_description_persists(self, client: TestClient, auth_headers: dict, test_site: ConstructionSite):
        """Test that inspection description persists through create, retrieve, and update."""
        # Create
        create_data = {
            "site_id": test_site.id,
            "title": "Persistence Test",
            "description": "Original description text",
            "inspection_date": date.today().isoformat(),
            "status": "draft"
        }
        
        create_response = client.post("/api/v1/inspections/", json=create_data, headers=auth_headers)
        assert create_response.status_code == 200
        created = create_response.json()
        assert created["description"] == "Original description text"
        
        inspection_id = created["id"]
        
        # Retrieve
        get_response = client.get(f"/api/v1/inspections/{inspection_id}", headers=auth_headers)
        assert get_response.status_code == 200
        retrieved = get_response.json()
        assert retrieved["description"] == "Original description text"
        
        # Update
        update_data = {
            "site_id": test_site.id,
            "title": "Persistence Test",
            "description": "Updated description text",
            "status": "scheduled"
        }
        
        update_response = client.put(f"/api/v1/inspections/{inspection_id}", json=update_data, headers=auth_headers)
        assert update_response.status_code == 200
        updated = update_response.json()
        assert updated["description"] == "Updated description text"
        
        # Verify one more time
        final_get = client.get(f"/api/v1/inspections/{inspection_id}", headers=auth_headers)
        assert final_get.status_code == 200
        final = final_get.json()
        assert final["description"] == "Updated description text"
