from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import json
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'ice-hub-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///icehub.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/img/products'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ==================== MODELS ====================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(15))
    address = db.Column(db.Text)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    orders = db.relationship('Order', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # Classic, Premium, Sugar-Free, Vegan
    flavor = db.Column(db.String(50), nullable=False)  # Chocolate, Vanilla, Strawberry, etc.
    description = db.Column(db.Text)
    ingredients = db.Column(db.Text)
    nutritional_info = db.Column(db.Text)
    image = db.Column(db.String(200))
    is_vegetarian = db.Column(db.Boolean, default=True)
    is_vegan = db.Column(db.Boolean, default=False)
    is_sugar_free = db.Column(db.Boolean, default=False)
    featured = db.Column(db.Boolean, default=False)
    discount = db.Column(db.Integer, default=0)
    in_stock = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Ice cream sizes with prices
    sizes = db.relationship('ProductSize', backref='product', cascade='all, delete-orphan')

class ProductSize(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    size = db.Column(db.String(20))  # Small (100ml), Medium (250ml), Large (500ml), Family (1L)
    price = db.Column(db.Integer, nullable=False)
    scoop_count = db.Column(db.Integer)  # Number of scoops

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(20), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    address = db.Column(db.Text, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)
    subtotal = db.Column(db.Integer, nullable=False)
    delivery_fee = db.Column(db.Integer, default=40)
    total = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, preparing, out-for-delivery, delivered
    special_instructions = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', cascade='all, delete-orphan')

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    size = db.Column(db.String(20))
    price = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

# ==================== DECORATORS ====================

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('You need admin privileges to access this page.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== ROUTES ====================

@app.route('/')
def index():
    featured_products = Product.query.filter_by(featured=True).limit(6).all()
    categories = db.session.query(Product.category).distinct().all()
    return render_template('index.html', products=featured_products, categories=categories)

@app.route('/menu')
def menu():
    category = request.args.get('category', 'all')
    flavor = request.args.get('flavor', 'all')
    dietary = request.args.get('dietary', 'all')
    
    query = Product.query
    
    if category != 'all':
        query = query.filter_by(category=category)
    if flavor != 'all':
        query = query.filter_by(flavor=flavor)
    if dietary == 'vegetarian':
        query = query.filter_by(is_vegetarian=True)
    elif dietary == 'vegan':
        query = query.filter_by(is_vegan=True)
    elif dietary == 'sugar-free':
        query = query.filter_by(is_sugar_free=True)
    
    products = query.all()
    flavors = db.session.query(Product.flavor).distinct().all()
    categories = db.session.query(Product.category).distinct().all()
    
    return render_template('menu.html', 
                         products=products,
                         flavors=[f[0] for f in flavors],
                         categories=[c[0] for c in categories],
                         selected_category=category,
                         selected_flavor=flavor,
                         selected_dietary=dietary)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    related_products = Product.query.filter_by(category=product.category).limit(4).all()
    return render_template('product_detail.html', product=product, related=related_products)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Login successful!', 'success')
            
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        phone = request.form.get('phone')
        
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('register'))
        
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already exists!', 'danger')
            return redirect(url_for('register'))
        
        existing_email = User.query.filter_by(email=email).first()
        if existing_email:
            flash('Email already registered!', 'danger')
            return redirect(url_for('register'))
        
        user = User(username=username, email=email, phone=phone)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/cart')
def cart():
    return render_template('cart.html')

@app.route('/orders')
@login_required
def orders():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('orders.html', orders=user_orders)

@app.route('/tracking')
def tracking():
    return render_template('tracking.html')

@app.route('/confirmation')
def confirmation():
    return render_template('confirmation.html')

# ==================== API ROUTES ====================

@app.route('/api/products', methods=['GET'])
def get_products():
    products = Product.query.all()
    products_data = []
    for product in products:
        products_data.append({
            'id': product.id,
            'name': product.name,
            'category': product.category,
            'flavor': product.flavor,
            'description': product.description,
            'ingredients': product.ingredients,
            'image': product.image,
            'is_vegetarian': product.is_vegetarian,
            'is_vegan': product.is_vegan,
            'is_sugar_free': product.is_sugar_free,
            'featured': product.featured,
            'discount': product.discount,
            'sizes': [{'size': s.size, 'price': s.price, 'scoops': s.scoop_count} for s in product.sizes]
        })
    return jsonify(products_data)

@app.route('/api/place-order', methods=['POST'])
@login_required
def place_order():
    try:
        data = request.json
        
        order_number = f"ICE{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        order = Order(
            order_number=order_number,
            user_id=current_user.id,
            full_name=data['fullName'],
            phone=data['phoneNumber'],
            address=data['address'],
            payment_method=data['paymentMethod'],
            subtotal=data['subtotal'],
            delivery_fee=40,
            total=data['total'],
            special_instructions=data.get('instructions', '')
        )
        
        db.session.add(order)
        db.session.flush()
        
        for item in data['items']:
            order_item = OrderItem(
                order_id=order.id,
                product_name=item['name'],
                size=item.get('size', ''),
                price=item['price'],
                quantity=item['quantity']
            )
            db.session.add(order_item)
        
        db.session.commit()
        
        return jsonify({'success': True, 'order_number': order_number})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== ADMIN ROUTES ====================

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_products = Product.query.count()
    total_orders = Order.query.count()
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html',
                         total_users=total_users,
                         total_products=total_products,
                         total_orders=total_orders,
                         recent_orders=recent_orders)

@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/products')
@login_required
@admin_required
def admin_products():
    products = Product.query.all()
    return render_template('admin/products.html', products=products)

@app.route('/admin/products/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_product():
    if request.method == 'POST':
        name = request.form.get('name')
        category = request.form.get('category')
        flavor = request.form.get('flavor')
        description = request.form.get('description')
        ingredients = request.form.get('ingredients')
        nutritional_info = request.form.get('nutritional_info')
        is_vegetarian = request.form.get('is_vegetarian') == 'on'
        is_vegan = request.form.get('is_vegan') == 'on'
        is_sugar_free = request.form.get('is_sugar_free') == 'on'
        featured = request.form.get('featured') == 'on'
        discount = int(request.form.get('discount', 0))
        
        image = request.files.get('image')
        image_filename = None
        if image and image.filename:
            filename = secure_filename(image.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            image_filename = f"{timestamp}_{filename}"
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
        
        product = Product(
            name=name,
            category=category,
            flavor=flavor,
            description=description,
            ingredients=ingredients,
            nutritional_info=nutritional_info,
            image=image_filename,
            is_vegetarian=is_vegetarian,
            is_vegan=is_vegan,
            is_sugar_free=is_sugar_free,
            featured=featured,
            discount=discount
        )
        
        db.session.add(product)
        db.session.flush()
        
        sizes = request.form.getlist('size[]')
        prices = request.form.getlist('price[]')
        scoops = request.form.getlist('scoops[]')
        
        for size, price, scoop in zip(sizes, prices, scoops):
            if size and price:
                product_size = ProductSize(
                    product_id=product.id,
                    size=size,
                    price=int(price),
                    scoop_count=int(scoop) if scoop else None
                )
                db.session.add(product_size)
        
        db.session.commit()
        flash('Ice cream added successfully!', 'success')
        return redirect(url_for('admin_products'))
    
    return render_template('admin/add_product.html')

@app.route('/admin/products/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.category = request.form.get('category')
        product.flavor = request.form.get('flavor')
        product.description = request.form.get('description')
        product.ingredients = request.form.get('ingredients')
        product.nutritional_info = request.form.get('nutritional_info')
        product.is_vegetarian = request.form.get('is_vegetarian') == 'on'
        product.is_vegan = request.form.get('is_vegan') == 'on'
        product.is_sugar_free = request.form.get('is_sugar_free') == 'on'
        product.featured = request.form.get('featured') == 'on'
        product.discount = int(request.form.get('discount', 0))
        
        image = request.files.get('image')
        if image and image.filename:
            filename = secure_filename(image.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            image_filename = f"{timestamp}_{filename}"
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
            product.image = image_filename
        
        ProductSize.query.filter_by(product_id=product.id).delete()
        
        sizes = request.form.getlist('size[]')
        prices = request.form.getlist('price[]')
        scoops = request.form.getlist('scoops[]')
        
        for size, price, scoop in zip(sizes, prices, scoops):
            if size and price:
                product_size = ProductSize(
                    product_id=product.id,
                    size=size,
                    price=int(price),
                    scoop_count=int(scoop) if scoop else None
                )
                db.session.add(product_size)
        
        db.session.commit()
        flash('Ice cream updated successfully!', 'success')
        return redirect(url_for('admin_products'))
    
    return render_template('admin/edit_product.html', product=product)

@app.route('/admin/products/delete/<int:product_id>', methods=['POST'])
@login_required
@admin_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if product.image:
        try:
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], product.image))
        except:
            pass
    
    db.session.delete(product)
    db.session.commit()
    flash('Ice cream deleted successfully!', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/orders')
@login_required
@admin_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders)

@app.route('/admin/orders/update-status/<int:order_id>', methods=['POST'])
@login_required
@admin_required
def update_order_status(order_id):
    order = Order.query.get_or_404(order_id)
    status = request.json.get('status')
    order.status = status
    db.session.commit()
    return jsonify({'success': True})

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

# ==================== INITIALIZATION ====================

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def create_admin_user():
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@icehub.com',
            phone='9876543210',
            address='Admin Office',
            is_admin=True
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('✅ Admin user created - Username: admin, Password: admin123')

def create_sample_icecreams():
    if Product.query.count() == 0:
        # Classic Flavors
        vanilla = Product(
            name='Classic Vanilla Bean',
            category='Classic',
            flavor='Vanilla',
            description='Creamy vanilla ice cream made with real Madagascar vanilla beans.',
            ingredients='Milk, Cream, Sugar, Vanilla Beans, Egg Yolks',
            nutritional_info='Serving Size: 100ml, Calories: 210, Fat: 12g',
            image='vanilla.jpg',
            is_vegetarian=True,
            is_vegan=False,
            is_sugar_free=False,
            featured=True,
            discount=0
        )
        db.session.add(vanilla)
        db.session.flush()
        vanilla.sizes.append(ProductSize(size='Small (100ml)', price=80, scoop_count=1))
        vanilla.sizes.append(ProductSize(size='Medium (250ml)', price=180, scoop_count=3))
        vanilla.sizes.append(ProductSize(size='Large (500ml)', price=320, scoop_count=6))
        
        chocolate = Product(
            name='Belgian Chocolate Dream',
            category='Premium',
            flavor='Chocolate',
            description='Rich and creamy Belgian chocolate ice cream for true chocolate lovers.',
            ingredients='Milk, Cream, Sugar, Belgian Chocolate, Cocoa Powder',
            nutritional_info='Serving Size: 100ml, Calories: 250, Fat: 15g',
            image='chocolate.jpg',
            is_vegetarian=True,
            is_vegan=False,
            is_sugar_free=False,
            featured=True,
            discount=10
        )
        db.session.add(chocolate)
        db.session.flush()
        chocolate.sizes.append(ProductSize(size='Small (100ml)', price=90, scoop_count=1))
        chocolate.sizes.append(ProductSize(size='Medium (250ml)', price=200, scoop_count=3))
        chocolate.sizes.append(ProductSize(size='Large (500ml)', price=360, scoop_count=6))
        
        strawberry = Product(
            name='Fresh Strawberry Fields',
            category='Classic',
            flavor='Strawberry',
            description='Made with real strawberries for a fruity and refreshing taste.',
            ingredients='Milk, Cream, Sugar, Fresh Strawberries, Natural Flavors',
            nutritional_info='Serving Size: 100ml, Calories: 190, Fat: 10g',
            image='strawberry.jpg',
            is_vegetarian=True,
            is_vegan=False,
            is_sugar_free=False,
            featured=True,
            discount=0
        )
        db.session.add(strawberry)
        db.session.flush()
        strawberry.sizes.append(ProductSize(size='Small (100ml)', price=80, scoop_count=1))
        strawberry.sizes.append(ProductSize(size='Medium (250ml)', price=180, scoop_count=3))
        strawberry.sizes.append(ProductSize(size='Large (500ml)', price=320, scoop_count=6))
        
        # Premium Flavors
        mango = Product(
            name='Alphonso Mango Magic',
            category='Premium',
            flavor='Mango',
            description='Luxurious ice cream made with premium Alphonso mangoes.',
            ingredients='Milk, Cream, Sugar, Alphonso Mango Pulp',
            nutritional_info='Serving Size: 100ml, Calories: 200, Fat: 11g',
            image='mango.jpg',
            is_vegetarian=True,
            is_vegan=False,
            is_sugar_free=False,
            featured=True,
            discount=5
        )
        db.session.add(mango)
        db.session.flush()
        mango.sizes.append(ProductSize(size='Small (100ml)', price=100, scoop_count=1))
        mango.sizes.append(ProductSize(size='Medium (250ml)', price=220, scoop_count=3))
        mango.sizes.append(ProductSize(size='Large (500ml)', price=400, scoop_count=6))
        
        # Sugar-Free Options
        sugar_free = Product(
            name='Sugar-Free Chocolate Delight',
            category='Sugar-Free',
            flavor='Chocolate',
            description='Guilt-free chocolate ice cream sweetened with stevia.',
            ingredients='Milk, Cream, Cocoa, Stevia, Natural Flavors',
            nutritional_info='Serving Size: 100ml, Calories: 120, Fat: 8g, Sugar: 2g',
            image='sugarfree.jpg',
            is_vegetarian=True,
            is_vegan=False,
            is_sugar_free=True,
            featured=True,
            discount=0
        )
        db.session.add(sugar_free)
        db.session.flush()
        sugar_free.sizes.append(ProductSize(size='Small (100ml)', price=100, scoop_count=1))
        sugar_free.sizes.append(ProductSize(size='Medium (250ml)', price=220, scoop_count=3))
        
        # Vegan Options
        vegan = Product(
            name='Vegan Coconut Dream',
            category='Vegan',
            flavor='Coconut',
            description='Creamy coconut-based ice cream, completely dairy-free.',
            ingredients='Coconut Milk, Sugar, Coconut Flakes, Natural Flavors',
            nutritional_info='Serving Size: 100ml, Calories: 180, Fat: 12g',
            image='vegan.jpg',
            is_vegetarian=True,
            is_vegan=True,
            is_sugar_free=False,
            featured=True,
            discount=0
        )
        db.session.add(vegan)
        db.session.flush()
        vegan.sizes.append(ProductSize(size='Small (100ml)', price=110, scoop_count=1))
        vegan.sizes.append(ProductSize(size='Medium (250ml)', price=240, scoop_count=3))
        
        db.session.commit()
        print('✅ Sample ice creams created successfully')

# ==================== CONTEXT PROCESSOR ====================

@app.context_processor
def inject_counts():
    """Make common counts available to all admin templates"""
    counts = {
        'unread_bookings_count': 0,
        'total_revenue': 0
    }
    
    if current_user.is_authenticated and current_user.is_admin:
        try:
            # Calculate total revenue from delivered orders
            delivered_orders = Order.query.filter_by(status='delivered').all()
            counts['total_revenue'] = sum(order.total for order in delivered_orders)
        except:
            pass
    
    return counts

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_admin_user()
        create_sample_icecreams()
    app.run(debug=True)