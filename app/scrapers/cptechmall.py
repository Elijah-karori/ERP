from .base import BaseScraper, ScrapedProduct

class CPTechMallScraper(BaseScraper):
    def get_category_urls(self):
        return [
            ("https://cptechmall.com/category/copper-cables-pkaud", "Copper Cables"),
            ("https://cptechmall.com/category/adss-cables-ahzkr", "ADSS Cables"),
            ("https://cptechmall.com/category/fiber-optic-accessories-srjcx", "Fiber Optic Accessories"),
        ]
