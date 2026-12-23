"""
Database seeding script for e-commerce database.
Seeds at least:
- 500 customers
- 100 products
- 1,000 orders
- Realistic order items, payments, and customer reviews.
Maintains relational integrity and realistic business data distributions.
"""

import random
from datetime import datetime, timedelta
import logging
from sqlalchemy.orm import Session
from app.database.connection import get_engine
from app.database.models import Base, Customer, Product, Order, OrderItem, Payment, Review

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Seed deterministic random for reproducibility
RANDOM_SEED = 42
random.seed(RANDOM_SEED)

FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa",
    "Matthew", "Betty", "Anthony", "Margaret", "Mark", "Sandra", "Donald", "Ashley",
    "Steven", "Kimberly", "Paul", "Emily", "Andrew", "Donna", "Joshua", "Michelle",
    "Kenneth", "Dorothy", "Kevin", "Carol", "Brian", "Amanda", "George", "Melissa",
    "Edward", "Deborah", "Ronald", "Stephanie", "Timothy", "Rebecca", "Jason", "Sharon",
    "Jeffrey", "Laura", "Ryan", "Cynthia", "Jacob", "Kathleen", "Gary", "Amy",
    "Nicholas", "Shirley", "Eric", "Angela", "Jonathan", "Helen", "Stephen", "Anna",
    "Larry", "Brenda", "Justin", "Pamela", "Scott", "Nicole", "Brandon", "Emma",
    "Benjamin", "Samantha", "Samuel", "Katherine", "Gregory", "Christine", "Frank", "Debra",
    "Alexander", "Rachel", "Raymond", "Catherine", "Patrick", "Carolyn", "Jack", "Janet",
    "Dennis", "Ruth", "Jerry", "Maria", "Tyler", "Heather", "Aaron", "Diane"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas",
    "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White",
    "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker", "Young",
    "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores",
    "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
    "Carter", "Roberts", "Gomez", "Phillips", "Evans", "Turner", "Diaz", "Parker",
    "Cruz", "Edwards", "Collins", "Reyes", "Stewart", "Morris", "Morales", "Murphy",
    "Cook", "Rogers", "Gutierrez", "Ortiz", "Morgan", "Cooper", "Peterson", "Bailey"
]

CITIES_AND_STATES = [
    ("New York", "NY"), ("Los Angeles", "CA"), ("Chicago", "IL"), ("Houston", "TX"),
    ("Phoenix", "AZ"), ("Philadelphia", "PA"), ("San Antonio", "TX"), ("San Diego", "CA"),
    ("Dallas", "TX"), ("San Jose", "CA"), ("Austin", "TX"), ("Jacksonville", "FL"),
    ("Fort Worth", "TX"), ("Columbus", "OH"), ("Charlotte", "NC"), ("San Francisco", "CA"),
    ("Indianapolis", "IN"), ("Seattle", "WA"), ("Denver", "CO"), ("Washington", "DC"),
    ("Boston", "MA"), ("El Paso", "TX"), ("Nashville", "TN"), ("Detroit", "MI"),
    ("Oklahoma City", "OK"), ("Portland", "OR"), ("Las Vegas", "NV"), ("Memphis", "TN"),
    ("Louisville", "KY"), ("Baltimore", "MD"), ("Milwaukee", "WI"), ("Albuquerque", "NM"),
    ("Tucson", "AZ"), ("Fresno", "CA"), ("Mesa", "AZ"), ("Sacramento", "CA"),
    ("Atlanta", "GA"), ("Kansas City", "MO"), ("Colorado Springs", "CO"), ("Raleigh", "NC"),
    ("Miami", "FL"), ("Virginia Beach", "VA"), ("Omaha", "NE"), ("Oakland", "CA"),
    ("Minneapolis", "MN"), ("Tulsa", "OK"), ("Arlington", "TX"), ("Tampa", "FL")
]

CATEGORIES_PRODUCTS = {
    "Electronics": [
        ("Noise-Canceling Wireless Headphones", 199.99),
        ("Smartphone 5G 128GB", 699.99),
        ("4K Ultra HD Smart TV 55-inch", 449.99),
        ("Mechanical Gaming Keyboard", 89.99),
        ("Wireless Ergonomic Mouse", 49.99),
        ("Bluetooth Portable Speaker", 59.99),
        ("Smartwatch with Heart Rate Monitor", 149.99),
        ("USB-C Fast Charging Dock", 39.99),
        ("1080p Streaming Webcam", 69.99),
        ("Dual Monitor Desk Mount", 79.99),
        ("External Solid State Drive 1TB", 109.99),
        ("True Wireless Earbuds", 79.99),
        ("Wi-Fi 6 Mesh Router System", 179.99),
        ("Action Camera 4K Waterproof", 129.99),
        ("E-Reader with Backlight", 119.99),
    ],
    "Apparel": [
        ("Classic Organic Cotton T-Shirt", 24.99),
        ("Slim-Fit Stretch Denim Jeans", 59.99),
        ("Water-Resistant Hooded Windbreaker", 89.99),
        ("Merino Wool Crewneck Sweater", 79.99),
        ("Athletic Moisture-Wicking Joggers", 44.99),
        ("Breathable Mesh Running Shoes", 84.99),
        ("Casual Canvas Slip-on Sneakers", 49.99),
        ("Polarized Aviator Sunglasses", 34.99),
        ("Genuine Leather Dress Belt", 39.99),
        ("Thermal Winter Knit Beanie", 19.99),
        ("Everyday Canvas Backpack", 49.99),
        ("Waterproof Hiking Boots", 129.99),
        ("Comfort-Flex Chino Pants", 49.99),
        ("Full-Zip Fleece Jacket", 64.99),
        ("Lightweight Puffer Vest", 54.99),
    ],
    "Home & Kitchen": [
        ("Stainless Steel Chef Knife 8-inch", 45.00),
        ("Non-Stick Ceramic Cookware Set 10pc", 159.99),
        ("Programmable Drip Coffee Maker", 69.99),
        ("Electric Gooseneck Pour-Over Kettle", 54.99),
        ("High-Speed Countertop Blender", 99.99),
        ("Air Fryer Digital 6-Quart", 89.99),
        ("Memory Foam Cooling Pillow", 39.99),
        ("Cast Iron Skillet Pre-Seasoned", 34.99),
        ("Bamboo Cutting Board Set", 29.99),
        ("Robotic Vacuum Cleaner", 219.99),
        ("Double-Wall Insulated Travel Mug", 24.99),
        ("Silicone Cooking Utensils 12pc", 28.99),
        ("Aroma Essential Oil Diffuser", 27.99),
        ("Egyptian Cotton Bath Towel Set", 49.99),
        ("Stainless Steel Trash Can 13Gal", 69.99),
    ],
    "Books": [
        ("Deep Learning and Neural Networks", 59.99),
        ("Clean Architecture in Practice", 44.99),
        ("Database Systems Engineering", 64.99),
        ("The Modern Entrepreneur's Playbook", 27.99),
        ("Financial Freedom Blueprint", 22.99),
        ("World History: From Antiquity to AI", 34.99),
        ("Mastering Python for Data Science", 49.99),
        ("The Science of Habit Formation", 19.99),
        ("Culinary Masterclass Cookbook", 32.50),
        ("Science Fiction Anthology Vol 1", 18.99),
        ("Principles of Cloud Architecture", 54.99),
        ("Mindful Living and Meditation", 16.99),
    ],
    "Beauty & Personal Care": [
        ("Hydrating Hyaluronic Acid Serum", 26.50),
        ("Gentle Daily Foaming Cleanser", 18.00),
        ("SPF 50 Mineral Sunscreen Lotion", 22.00),
        ("Ultrasonic Electric Toothbrush", 69.99),
        ("Nourishing Argan Hair Oil", 24.99),
        ("Shea Butter Body Moisturizer", 19.50),
        ("Vitamin C Brightening Cream", 29.99),
        ("Professional Ionic Hair Dryer", 79.99),
        ("Organic Lip Balm 4-Pack", 12.99),
        ("Charcoal Clay Detox Mask", 21.00),
        ("Beard Grooming and Trimming Kit", 34.99),
        ("Exfoliating Coffee Body Scrub", 17.50),
    ],
    "Sports & Outdoors": [
        ("High-Density Yoga Mat with Strap", 32.99),
        ("Adjustable Dumbbell Set (Pair)", 189.99),
        ("Resistance Bands Exercise Set", 24.99),
        ("Insulated Stainless Water Bottle 32oz", 28.99),
        ("Compact Ultralight Camping Tent 2-Person", 129.99),
        ("Trekking Poles Aluminum Pair", 39.99),
        ("LED Rechargeable Headlamp", 22.99),
        ("Bicycle Helmet Impact-Resistant", 44.99),
        ("Microfiber Quick-Dry Sports Towel", 15.99),
        ("Foam Roller for Muscle Recovery", 21.99),
        ("Inflatable Stand Up Paddle Board", 329.99),
        ("Speed Jump Rope with Ball Bearings", 14.99),
    ],
    "Toys & Games": [
        ("STEM Robotic Building Kit", 59.99),
        ("Strategic Civilization Board Game", 49.99),
        ("1000-Piece Landscape Jigsaw Puzzle", 18.99),
        ("Remote Control High-Speed Off-Road Car", 45.99),
        ("Magnetic Architectural Blocks 100pc", 38.99),
        ("Classic Wooden Chess & Checkers Set", 29.99),
        ("Watercolor Art Painting Studio Set", 25.99),
        ("Interactive Talking Globe for Kids", 54.99),
        ("Drone with 1080p HD Camera", 69.99),
        ("Mechanical Marble Run Wooden Puzzle", 36.99),
        ("Family Card Game Trivia Pack", 19.99),
    ],
    "Grocery & Gourmet": [
        ("Single-Origin Colombian Coffee Beans 2lb", 24.99),
        ("Extra Virgin Cold-Pressed Olive Oil 1L", 21.99),
        ("Artisan Raw Organic Honey 16oz", 16.99),
        ("Dark Chocolate Truffles Gift Box", 19.99),
        ("Japanese Ceremonial Grade Matcha 100g", 28.99),
        ("Gourmet Himalayan Pink Salt Grinder", 12.99),
        ("Organic Medjool Dates 2lb Box", 18.50),
        ("Pure Maple Syrup Grade A 32oz", 22.50),
        ("Roasted Pistachios Salt & Pepper 1lb", 14.99),
        ("Organic Herbal Tea Assortment 40 Bags", 15.99),
    ],
}

ORDER_STATUSES = ["delivered", "shipped", "processing", "pending", "cancelled"]
STATUS_WEIGHTS = [0.65, 0.15, 0.08, 0.07, 0.05]

PAYMENT_METHODS = ["credit_card", "paypal", "apple_pay", "debit_card", "bank_transfer"]
PAYMENT_WEIGHTS = [0.45, 0.25, 0.15, 0.10, 0.05]

REVIEW_TEMPLATES_POSITIVE = [
    "Absolutely love this! Exceeded my expectations in quality and build.",
    "Great value for money. Very fast delivery and excellent packaging.",
    "Highly recommended! Works exactly as described.",
    "Top notch quality. Will definitely purchase again.",
    "Fantastic product! One of the best purchases I have made this year."
]

REVIEW_TEMPLATES_NEUTRAL = [
    "Decent product for the price. Works fine but nothing extraordinary.",
    "Average quality. Does the job, but took a bit longer to arrive.",
    "Satisfactory, though there is room for improvement in materials."
]

REVIEW_TEMPLATES_NEGATIVE = [
    "Disappointed with the quality. Did not match the description.",
    "Had issues within a couple weeks of usage.",
    "Not worth the price. Expected much better durability."
]


def seed_database(reset: bool = True):
    engine = get_engine(readonly=False)
    if reset:
        logger.info("Dropping existing tables and creating fresh schema...")
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    session = Session(bind=engine)
    try:
        # Check if already seeded
        existing_customers = session.query(Customer).count()
        if existing_customers >= 500:
            logger.info(f"Database already seeded with {existing_customers} customers. Skipping.")
            return

        logger.info("--- Starting Database Seeding ---")

        # 1. Seed Products (at least 100 products)
        products_list = []
        for category, items in CATEGORIES_PRODUCTS.items():
            for name, price in items:
                p = Product(
                    product_name=name,
                    category=category,
                    price=price,
                    stock_quantity=random.randint(15, 400),
                )
                session.add(p)
                products_list.append(p)
        session.flush()
        logger.info(f"Seeded {len(products_list)} products.")

        # 2. Seed Customers (at least 500 customers)
        num_customers = 550
        customers_list = []
        base_date = datetime(2024, 1, 1)
        used_emails = set()

        for i in range(num_customers):
            fn = random.choice(FIRST_NAMES)
            ln = random.choice(LAST_NAMES)
            city, state = random.choice(CITIES_AND_STATES)
            email = f"{fn.lower()}.{ln.lower()}{i+10}@example.com"
            while email in used_emails:
                email = f"{fn.lower()}.{ln.lower()}{random.randint(1000, 99999)}@example.com"
            used_emails.add(email)

            signup_days = random.randint(0, 700)
            signup_date = base_date + timedelta(days=signup_days, hours=random.randint(0, 23))

            c = Customer(
                customer_name=f"{fn} {ln}",
                email=email,
                city=city,
                state=state,
                signup_date=signup_date,
            )
            session.add(c)
            customers_list.append(c)
        session.flush()
        logger.info(f"Seeded {len(customers_list)} customers.")

        # 3. Seed Orders (at least 1,200 orders for healthy sample size)
        num_orders = 1350
        orders_list = []
        order_items_list = []
        payments_list = []

        now = datetime.now()

        for _ in range(num_orders):
            customer = random.choice(customers_list)
            # Order date must be on or after customer signup date
            days_after_signup = random.randint(0, 200)
            order_date = min(customer.signup_date + timedelta(days=days_after_signup, hours=random.randint(1, 23)), now)

            order_status = random.choices(ORDER_STATUSES, weights=STATUS_WEIGHTS)[0]
            payment_method = random.choices(PAYMENT_METHODS, weights=PAYMENT_WEIGHTS)[0]

            # Choose 1 to 5 order items
            num_items = random.choices([1, 2, 3, 4, 5], weights=[0.50, 0.30, 0.12, 0.05, 0.03])[0]
            chosen_products = random.sample(products_list, num_items)

            total_amount = 0.0
            temp_items = []
            for prod in chosen_products:
                qty = random.choices([1, 2, 3, 4], weights=[0.70, 0.20, 0.07, 0.03])[0]
                unit_price = prod.price
                line_total = round(qty * unit_price, 2)
                total_amount += line_total
                temp_items.append((prod.product_id, qty, unit_price))

            total_amount = round(total_amount, 2)

            order = Order(
                customer_id=customer.customer_id,
                order_date=order_date,
                order_status=order_status,
                total_amount=total_amount,
                payment_method=payment_method,
            )
            session.add(order)
            session.flush()
            orders_list.append(order)

            # Create Order Items
            for pid, qty, uprice in temp_items:
                oi = OrderItem(
                    order_id=order.order_id,
                    product_id=pid,
                    quantity=qty,
                    unit_price=uprice,
                )
                session.add(oi)
                order_items_list.append(oi)

            # Create Payment Record
            if order_status == "cancelled":
                pay_status = random.choice(["failed", "refunded"])
            elif order_status in ["delivered", "shipped"]:
                pay_status = "completed"
            else:
                pay_status = random.choices(["completed", "pending"], weights=[0.8, 0.2])[0]

            payment = Payment(
                order_id=order.order_id,
                payment_date=order_date + timedelta(minutes=random.randint(1, 30)),
                payment_status=pay_status,
                payment_amount=total_amount,
            )
            session.add(payment)
            payments_list.append(payment)

        session.flush()
        logger.info(f"Seeded {len(orders_list)} orders, {len(order_items_list)} order items, and {len(payments_list)} payments.")

        # 4. Seed Reviews (at least 600 realistic reviews)
        num_reviews = 650
        reviews_list = []
        for _ in range(num_reviews):
            customer = random.choice(customers_list)
            product = random.choice(products_list)
            rating = random.choices([5, 4, 3, 2, 1], weights=[0.55, 0.25, 0.10, 0.06, 0.04])[0]

            if rating >= 4:
                text_review = random.choice(REVIEW_TEMPLATES_POSITIVE)
            elif rating == 3:
                text_review = random.choice(REVIEW_TEMPLATES_NEUTRAL)
            else:
                text_review = random.choice(REVIEW_TEMPLATES_NEGATIVE)

            review_date = customer.signup_date + timedelta(days=random.randint(5, 300))
            review_date = min(review_date, now)

            rev = Review(
                customer_id=customer.customer_id,
                product_id=product.product_id,
                rating=rating,
                review_text=text_review,
                review_date=review_date,
            )
            session.add(rev)
            reviews_list.append(rev)

        session.commit()
        logger.info(f"Seeded {len(reviews_list)} reviews.")
        logger.info("--- Database Seeding Successfully Completed ---")

    except Exception as e:
        session.rollback()
        logger.error(f"Error seeding database: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed_database()
