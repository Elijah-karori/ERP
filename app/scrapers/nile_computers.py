from .base import BaseScraper, ScrapedProduct

class NileComputersScraper(BaseScraper):
    def get_category_urls(self):
        return [
            ("https://nilecomputers.co.ke/product-category/fibre-optic-accessories/", "Fibre Optic Accessories"),
        ]
