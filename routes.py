from flask import request, jsonify
from extensions import db
from models import User, Product, Cart
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity


def register_routes(app):

    # 🏠 HOME
    @app.route("/")
    def home():
        return jsonify({"message": "Online Grocery Backend Running"})


    # 🔐 SIGNUP
    @app.route("/signup", methods=["POST"])
    def signup():
        data = request.get_json()

        username = data.get("username")
        password = data.get("password")

        if not username or not password:
            return jsonify({"message": "Username and password required"}), 400

        if User.query.filter_by(username=username).first():
            return jsonify({"message": "User already exists"}), 400

        user = User(username=username)
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        return jsonify({"message": "User created successfully"}), 201


    # 🔐 LOGIN
    @app.route("/login", methods=["POST"])
    def login():
        data = request.get_json()

        username = data.get("username")
        password = data.get("password")

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            token = create_access_token(identity=str(user.id))
            return jsonify({
                "message": "Login successful",
                "access_token": token
            })

        return jsonify({"message": "Invalid credentials"}), 401


    # ➕ ADD PRODUCT
    @app.route("/products", methods=["POST"])
    @jwt_required()
    def add_product():
        data = request.get_json()

        name = data.get("name")
        price = data.get("price")

        if not name or price is None:
            return jsonify({"message": "Name and price required"}), 400

        try:
            price = float(price)
        except:
            return jsonify({"message": "Invalid price"}), 400

        product = Product(name=name, price=price)

        db.session.add(product)
        db.session.commit()

        return jsonify({"message": "Product added successfully"}), 201


    # 📦 GET PRODUCTS
    @app.route("/products", methods=["GET"])
    def get_products():
        products = Product.query.all()

        return jsonify([
            {
                "id": p.id,
                "name": p.name,
                "price": p.price
            }
            for p in products
        ])


    # 🛒 ADD TO CART (FIXED - NO DUPLICATES ISSUE)
    @app.route("/cart", methods=["POST"])
    @jwt_required()
    def add_to_cart():
        user_id = int(get_jwt_identity())
        data = request.get_json()

        product_id = data.get("product_id")
        quantity = data.get("quantity", 1)

        if not product_id:
            return jsonify({"message": "product_id required"}), 400

        existing = Cart.query.filter_by(
            user_id=user_id,
            product_id=product_id
        ).first()

        if existing:
            existing.quantity += quantity
        else:
            db.session.add(Cart(
                user_id=user_id,
                product_id=product_id,
                quantity=quantity
            ))

        db.session.commit()

        return jsonify({"message": "Cart updated successfully"}), 200


    # 📦 VIEW CART
    @app.route("/cart", methods=["GET"])
    @jwt_required()
    def view_cart():
        user_id = int(get_jwt_identity())

        items = Cart.query.filter_by(user_id=user_id).all()

        result = []

        for item in items:
            product = Product.query.get(item.product_id)

            result.append({
                "cart_id": item.id,
                "product_id": item.product_id,
                "product_name": product.name if product else None,
                "price": product.price if product else 0,
                "quantity": item.quantity,
                "total": item.quantity * product.price if product else 0
            })

        return jsonify(result)


    # ❌ DELETE PRODUCT
    @app.route("/products/<int:id>", methods=["DELETE"])
    @jwt_required()
    def delete_product(id):

        product = Product.query.get(id)

        if not product:
            return jsonify({"message": "Product not found"}), 404

        db.session.delete(product)
        db.session.commit()

        return jsonify({"message": "Product deleted"})


    # ✏️ UPDATE PRODUCT
    @app.route("/products/<int:id>", methods=["PUT"])
    @jwt_required()
    def update_product(id):

        product = Product.query.get(id)

        if not product:
            return jsonify({"message": "Product not found"}), 404

        data = request.get_json()

        product.name = data.get("name", product.name)
        product.price = data.get("price", product.price)

        db.session.commit()

        return jsonify({"message": "Product updated"})


    # 💰 CART TOTAL
    @app.route("/cart/total", methods=["GET"])
    @jwt_required()
    def cart_total():

        user_id = int(get_jwt_identity())

        items = Cart.query.filter_by(user_id=user_id).all()

        total = sum(item.quantity * item.product.price for item in items)

        return jsonify({"total_price": total})


    # ❌ REMOVE CART ITEM
    @app.route("/cart/<int:id>", methods=["DELETE"])
    @jwt_required()
    def remove_from_cart(id):

        user_id = int(get_jwt_identity())

        cart_item = Cart.query.filter_by(id=id, user_id=user_id).first()

        if not cart_item:
            return jsonify({"message": "Cart item not found"}), 404

        db.session.delete(cart_item)
        db.session.commit()

        return jsonify({"message": "Item removed from cart"})


    # ✏️ UPDATE CART QUANTITY
    @app.route("/cart/<int:id>", methods=["PUT"])
    @jwt_required()
    def update_cart_quantity(id):

        user_id = int(get_jwt_identity())

        cart_item = Cart.query.filter_by(id=id, user_id=user_id).first()

        if not cart_item:
            return jsonify({"message": "Cart item not found"}), 404

        data = request.get_json()
        quantity = data.get("quantity")

        if not quantity or quantity <= 0:
            return jsonify({"message": "Invalid quantity"}), 400

        cart_item.quantity = quantity
        db.session.commit()

        return jsonify({"message": "Cart updated successfully"})


    # 🧾 CHECKOUT
    @app.route("/checkout", methods=["POST"])
    @jwt_required()
    def checkout():

        user_id = int(get_jwt_identity())

        items = Cart.query.filter_by(user_id=user_id).all()

        if not items:
            return jsonify({"message": "Cart is empty"}), 400

        total = sum(item.quantity * item.product.price for item in items)

        for item in items:
            db.session.delete(item)

        db.session.commit()

        return jsonify({
            "message": "Order placed successfully",
            "total_paid": total
        })