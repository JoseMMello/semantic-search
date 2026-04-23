from backend.app.catalog.mock_products import MOCK_PRODUCTS
from backend.app.catalog.models import CatalogDocument


class CatalogRepository:
    def list_products(self) -> list[CatalogDocument]:
        return MOCK_PRODUCTS
