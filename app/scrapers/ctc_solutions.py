# app/scrapers/ctc_solutions.py
from app.scrapers.base import BaseScraper

class CTCSolutionsScraper(BaseScraper):
    def get_category_urls(self):
        return [
            ("https://ctc.co.ke/product-category/fiber-optic-cables/", "Fiber Optic Cables"),
            ("https://ctc.co.ke/product-category/networking-equipment/", "Networking Equipment"),
            ("https://ctc.co.ke/product-category/copper-cables/", "Copper Cables"),
            ("https://ctc.co.ke/product-category/routers-switches/", "Routers & Switches"),
            ("https://ctc.co.ke/product-category/accessories/", "Accessories"),
        ]
