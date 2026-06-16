# ============================================================
# PARANÁ – ONLINE ELECTRONICS SHOPPING APPLICATION
# QHO442 – Introduction to Databases – AE2 Part 2
# ============================================================
# This text-based application allows a shopper to interact
# with the Paraná online electronics shopping database.
# ============================================================

import sqlite3
from datetime import date

# ── Database connection ──────────────────────────────────────
DB_PATH = "parana.db"


def get_connection():
    """Open and return a database connection with FK enforcement."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ── Supplied helper function (Part 2a requirement) ───────────
def _display_options(all_options, title, type):
    """
    Display a numbered list of options and return the id of
    the selected option.
    all_options : list of (id, description) tuples from a query
    title       : heading text printed above the list
    type        : label used in the selection prompt
    """
    option_num = 1
    option_list = []
    print("\n", title, "\n")
    for option in all_options:
        code = option[0]
        desc = option[1]
        print("{0}.\t{1}".format(option_num, desc))
        option_num = option_num + 1
        option_list.append(code)
    selected_option = 0
    while selected_option > len(option_list) or selected_option == 0:
        prompt = "Enter the number against the " + type + " you want to choose: "
        try:
            selected_option = int(input(prompt))
            if selected_option < 1 or selected_option > len(option_list):
                print("Invalid selection. Please try again.")
                selected_option = 0
        except ValueError:
            print("Please enter a valid number.")
            selected_option = 0
    return option_list[selected_option - 1]


# ── Basket display helper ────────────────────────────────────
def display_basket(conn, basket_id):
    """
    Display all items in the current basket with a total cost.
    Returns the number of items in the basket.
    """
    cur = conn.cursor()
    cur.execute("""
        SELECT bc.product_id,
               bc.seller_id,
               p.product_description,
               s.seller_name,
               bc.quantity,
               bc.price,
               bc.quantity * bc.price AS total
        FROM   basket_contents bc
        JOIN   products p ON bc.product_id = p.product_id
        JOIN   sellers  s ON bc.seller_id  = s.seller_id
        WHERE  bc.basket_id = ?
        ORDER  BY p.product_description
    """, (basket_id,))
    rows = cur.fetchall()

    if not rows:
        print("\nYour basket is empty")
        return 0

    # Print header
    print("\nBasket Contents")
    print("-" * 16)
    print(f"{'Basket Item':<12} {'Product Description':<45} {'Seller Name':<20} {'Qty':>4} {'Price':>9} {'Total':>10}")

    basket_total = 0.0
    item_num = 1
    for row in rows:
        prod_desc, seller_name, qty, price, total = row[2], row[3], row[4], row[5], row[6]
        print(f"{item_num:<12} {prod_desc:<45} {seller_name:<20} {qty:>4} £{price:>8.2f} £{total:>9.2f}")
        basket_total += total
        item_num += 1

    print(f"\n{'':>83} {'Basket Total':<12} £{basket_total:>9.2f}")
    return len(rows)


# ── Option 1: Display order history ─────────────────────────
def display_order_history(conn, shopper_id):
    """Display all past orders for the shopper, most recent first."""
    cur = conn.cursor()
    cur.execute("""
        SELECT so.order_id,
               so.order_date,
               p.product_description,
               s.seller_name,
               op.price,
               op.quantity,
               op.ordered_product_status
        FROM   shopper_orders   so
        JOIN   ordered_products op ON so.order_id    = op.order_id
        JOIN   products         p  ON op.product_id  = p.product_id
        JOIN   sellers          s  ON op.seller_id   = s.seller_id
        WHERE  so.shopper_id = ?
        ORDER  BY so.order_date DESC, so.order_id DESC
    """, (shopper_id,))
    rows = cur.fetchall()

    if not rows:
        print("\nNo orders placed by this customer")
    else:
        print(f"\n{'OrderID':<10} {'Order Date':<12} {'Product Description':<45} {'Seller':<20} {'Price':>9} {'Qty':>4} {'Status':<12}")
        print("-" * 120)
        current_order = None
        for row in rows:
            order_id, order_date, prod_desc, seller_name, price, qty, status = row
            # Only print order_id and date on first line of each order
            if order_id != current_order:
                print(f"{order_id:<10} {order_date:<12} {prod_desc:<45} {seller_name:<20} £{price:>8.2f} {qty:>4} {status:<12}")
                current_order = order_id
            else:
                print(f"{'':10} {'':12} {prod_desc:<45} {seller_name:<20} £{price:>8.2f} {qty:>4} {status:<12}")

    input("\nPress Enter to return to the main menu...")


# ── Option 2: Add an item to the basket ─────────────────────
def add_to_basket(conn, shopper_id, basket_id):
    """
    Guide the shopper through selecting a category, product,
    seller and quantity, then add the item to the basket.
    Returns the (possibly newly created) basket_id.
    """
    cur = conn.cursor()

    # Step i – display product categories in alphabetical order
    cur.execute("""
        SELECT category_id, category_description
        FROM   categories
        ORDER  BY category_description
    """)
    categories = cur.fetchall()
    category_id = _display_options(categories, "Product Categories", "product category")

    # Step iii – display products in selected category
    cur.execute("""
        SELECT p.product_id, p.product_description
        FROM   products p
        WHERE  p.category_id = ?
          AND  p.product_status = 'Available'
        ORDER  BY p.product_description
    """, (category_id,))
    products = cur.fetchall()
    if not products:
        print("\nNo products available in this category.")
        input("Press Enter to return to the main menu...")
        return basket_id
    product_id = _display_options(products, "Products", "product")

    # Step v – display sellers for selected product
    cur.execute("""
        SELECT ps.seller_id, s.seller_name || ' (£' || ROUND(ps.price,2) || ')'
        FROM   product_sellers ps
        JOIN   sellers         s ON ps.seller_id = s.seller_id
        WHERE  ps.product_id = ?
        ORDER  BY s.seller_name
    """, (product_id,))
    sellers = cur.fetchall()
    if not sellers:
        print("\nNo sellers available for this product.")
        input("Press Enter to return to the main menu...")
        return basket_id
    seller_id = _display_options(sellers, "Sellers who sell this product", "seller")

    # Step vii – prompt for quantity (must be > 0)
    quantity = 0
    while quantity <= 0:
        try:
            quantity = int(input("Enter the quantity of the selected product you want to buy: "))
            if quantity <= 0:
                print("The quantity must be greater than 0")
        except ValueError:
            print("Please enter a valid number.")
            quantity = 0

    # Step viii – get price from product_sellers
    cur.execute("""
        SELECT price FROM product_sellers
        WHERE  product_id = ? AND seller_id = ?
    """, (product_id, seller_id))
    price = cur.fetchone()[0]

    try:
        # Step ix – create basket if one doesn't exist yet today
        if basket_id is None:
            cur.execute("""
                SELECT seq FROM sqlite_sequence WHERE name = 'shopper_baskets'
            """)
            row = cur.fetchone()
            next_basket_id = (row[0] + 1) if row else 1
            cur.execute("""
                INSERT INTO shopper_baskets (basket_id, shopper_id, basket_created_date_time)
                VALUES (?, ?, DATETIME('now'))
            """, (next_basket_id, shopper_id))
            basket_id = next_basket_id

        # Step x – insert item into basket_contents
        cur.execute("""
            INSERT INTO basket_contents (basket_id, product_id, seller_id, quantity, price)
            VALUES (?, ?, ?, ?, ?)
        """, (basket_id, product_id, seller_id, quantity, price))

        # Step xi – commit
        conn.commit()
        print("\nItem added to your basket")

    except sqlite3.Error as e:
        conn.rollback()
        print(f"\nError adding item to basket: {e}")

    input("Press Enter to return to the main menu...")
    return basket_id


# ── Option 3: View basket ────────────────────────────────────
def view_basket(conn, basket_id):
    """Display the current basket contents and total."""
    if basket_id is None:
        print("\nYour basket is empty")
    else:
        display_basket(conn, basket_id)
    input("\nPress Enter to return to the main menu...")


# ── Option 4: Change quantity of an item ─────────────────────
def change_quantity(conn, basket_id):
    """Allow the shopper to change the quantity of a basket item."""
    if basket_id is None:
        print("\nYour basket is empty")
        input("Press Enter to return to the main menu...")
        return

    num_items = display_basket(conn, basket_id)
    if num_items == 0:
        input("Press Enter to return to the main menu...")
        return

    cur = conn.cursor()

    # Get ordered list of basket items (matches display order)
    cur.execute("""
        SELECT bc.product_id, bc.seller_id
        FROM   basket_contents bc
        JOIN   products p ON bc.product_id = p.product_id
        WHERE  bc.basket_id = ?
        ORDER  BY p.product_description
    """, (basket_id,))
    items = cur.fetchall()

    # Step ii – if more than one item, ask which to update
    if num_items > 1:
        item_num = 0
        while item_num < 1 or item_num > num_items:
            try:
                item_num = int(input("\nEnter the basket item no. of the item you want to change: "))
                if item_num < 1 or item_num > num_items:
                    print("The basket item no. you have entered is invalid")
                    item_num = 0
            except ValueError:
                print("Please enter a valid number.")
                item_num = 0
    else:
        item_num = 1

    selected_product_id, selected_seller_id = items[item_num - 1]

    # Step iii – prompt for new quantity
    new_qty = 0
    while new_qty <= 0:
        try:
            new_qty = int(input("Enter the new quantity of the selected product you want to buy: "))
            if new_qty <= 0:
                print("The quantity must be greater than 0")
        except ValueError:
            print("Please enter a valid number.")
            new_qty = 0

    # Step iv – update basket_contents
    try:
        cur.execute("""
            UPDATE basket_contents
            SET    quantity = ?
            WHERE  basket_id  = ?
              AND  product_id = ?
              AND  seller_id  = ?
        """, (new_qty, basket_id, selected_product_id, selected_seller_id))
        conn.commit()
    except sqlite3.Error as e:
        conn.rollback()
        print(f"\nError updating quantity: {e}")
        input("Press Enter to return to the main menu...")
        return

    # Step v – display updated basket
    display_basket(conn, basket_id)
    input("\nPress Enter to return to the main menu...")


# ── Option 5: Remove an item from the basket ─────────────────
def remove_from_basket(conn, basket_id):
    """Allow the shopper to remove an item from their basket."""
    if basket_id is None:
        print("\nYour basket is empty")
        input("Press Enter to return to the main menu...")
        return

    num_items = display_basket(conn, basket_id)
    if num_items == 0:
        input("Press Enter to return to the main menu...")
        return

    cur = conn.cursor()

    # Get ordered list of basket items
    cur.execute("""
        SELECT bc.product_id, bc.seller_id
        FROM   basket_contents bc
        JOIN   products p ON bc.product_id = p.product_id
        WHERE  bc.basket_id = ?
        ORDER  BY p.product_description
    """, (basket_id,))
    items = cur.fetchall()

    # Step ii – if more than one item, ask which to remove
    if num_items > 1:
        item_num = 0
        while item_num < 1 or item_num > num_items:
            try:
                item_num = int(input("\nEnter the basket item no. of the item you want to remove: "))
                if item_num < 1 or item_num > num_items:
                    print("The basket item no. you have entered is invalid")
                    item_num = 0
            except ValueError:
                print("Please enter a valid number.")
                item_num = 0
    else:
        item_num = 1

    selected_product_id, selected_seller_id = items[item_num - 1]

    # Step iii – confirm removal
    confirm = input("Do you definitely want to delete this product from your basket (Y/N)? ").strip().upper()

    if confirm == 'Y':
        try:
            # Step iv – delete from basket_contents
            cur.execute("""
                DELETE FROM basket_contents
                WHERE  basket_id  = ?
                  AND  product_id = ?
                  AND  seller_id  = ?
            """, (basket_id, selected_product_id, selected_seller_id))
            conn.commit()
        except sqlite3.Error as e:
            conn.rollback()
            print(f"\nError removing item: {e}")
            input("Press Enter to return to the main menu...")
            return

    # Step v – show updated basket or empty message
    display_basket(conn, basket_id)
    input("\nPress Enter to return to the main menu...")


# ── Option 6: Checkout ───────────────────────────────────────
def checkout(conn, shopper_id, basket_id):
    """
    Checkout the basket: create an order, move basket items to
    ordered_products, then delete the basket. All as one transaction.
    Returns None for basket_id after successful checkout.
    """
    if basket_id is None:
        print("\nYour basket is empty. Nothing to checkout.")
        input("Press Enter to return to the main menu...")
        return basket_id

    num_items = display_basket(conn, basket_id)
    if num_items == 0:
        input("Press Enter to return to the main menu...")
        return basket_id

    # Step ii – ask shopper to confirm checkout
    confirm = input("\nDo you wish to proceed with the checkout (Y or N)? ").strip().upper()
    if confirm != 'Y':
        input("Press Enter to return to the main menu...")
        return basket_id

    cur = conn.cursor()
    try:
        # Step vi – begin transaction (autocommit is off by default)

        # Step iii – insert new order into shopper_orders
        cur.execute("""
            INSERT INTO shopper_orders (shopper_id, order_date, order_status)
            VALUES (?, DATE('now'), 'Placed')
        """, (shopper_id,))
        new_order_id = cur.lastrowid

        # Retrieve basket contents before deleting
        cur.execute("""
            SELECT product_id, seller_id, quantity, price
            FROM   basket_contents
            WHERE  basket_id = ?
        """, (basket_id,))
        basket_items = cur.fetchall()

        # Step iv – insert each basket item into ordered_products
        for item in basket_items:
            product_id, seller_id, quantity, price = item
            cur.execute("""
                INSERT INTO ordered_products
                       (order_id, product_id, seller_id, quantity, price, ordered_product_status)
                VALUES (?, ?, ?, ?, ?, 'Placed')
            """, (new_order_id, product_id, seller_id, quantity, price))

        # Step v – delete basket contents and basket
        cur.execute("DELETE FROM basket_contents WHERE basket_id = ?", (basket_id,))
        cur.execute("DELETE FROM shopper_baskets WHERE basket_id = ?", (basket_id,))

        # Step vi – commit the transaction
        conn.commit()

        # Step vii – success message
        print("\nCheckout complete, your order has been placed")
        basket_id = None

    except sqlite3.Error as e:
        # Rollback on any error
        conn.rollback()
        print(f"\nCheckout failed. Changes have been rolled back. Error: {e}")

    input("Press Enter to return to the main menu...")
    return basket_id


# ── Main application ─────────────────────────────────────────
def main():
    conn = get_connection()
    cur = conn.cursor()

    # ── Part 2a i – prompt for shopper_id ───────────────────
    try:
        shopper_id = int(input("Please enter your shopper ID: "))
    except ValueError:
        print("Invalid shopper ID. Exiting.")
        conn.close()
        return

    # Look up shopper
    cur.execute("""
        SELECT shopper_first_name, shopper_surname
        FROM   shoppers
        WHERE  shopper_id = ?
    """, (shopper_id,))
    shopper = cur.fetchone()

    if not shopper:
        print("Shopper ID not found. Exiting.")
        conn.close()
        return

    print(f"\nWelcome, {shopper[0]} {shopper[1]}!")

    # ── Part 2a iii – resume today's basket if one exists ───
    cur.execute("""
        SELECT basket_id
        FROM   shopper_baskets
        WHERE  shopper_id = ?
          AND  DATE(basket_created_date_time) = DATE('now')
        ORDER  BY basket_created_date_time DESC
        LIMIT  1
    """, (shopper_id,))
    result = cur.fetchone()
    basket_id = result[0] if result else None

    if basket_id:
        print(f"Resuming your basket from earlier today (Basket ID: {basket_id})")

    # ── Main menu loop ───────────────────────────────────────
    while True:
        print("""
PARANÁ – SHOPPER MAIN MENU
1. Display your order history
2. Add an item to your basket
3. View your basket
4. Change the quantity of an item in your basket
5. Remove an item from your basket
6. Checkout
7. Exit""")

        try:
            choice = int(input("\nEnter your choice: "))
        except ValueError:
            print("Please enter a number between 1 and 7.")
            continue

        if choice == 1:
            display_order_history(conn, shopper_id)

        elif choice == 2:
            basket_id = add_to_basket(conn, shopper_id, basket_id)

        elif choice == 3:
            view_basket(conn, basket_id)

        elif choice == 4:
            change_quantity(conn, basket_id)

        elif choice == 5:
            remove_from_basket(conn, basket_id)

        elif choice == 6:
            basket_id = checkout(conn, shopper_id, basket_id)

        elif choice == 7:
            print("\nThank you for shopping with Paraná. Goodbye!")
            break

        else:
            print("Invalid choice. Please enter a number between 1 and 7.")

    conn.close()


# ── Entry point ──────────────────────────────────────────────
if __name__ == "__main__":
    main()
