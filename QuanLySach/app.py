import os, uuid
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
from sqlalchemy import func, or_, and_, extract
from models import db, Category, Book, Order, OrderItem, OrderHistory
from forms import CheckoutForm, BookForm, CategoryForm, EmptyForm

app = Flask(__name__)
app.config["SECRET_KEY"] = "super-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///qlsach.db"
app.config["UPLOAD_FOLDER"] = "static/uploads"
db.init_app(app)

with app.app_context():
    db.create_all()
    # Nếu chưa có danh mục nào thì mới tạo dữ liệu mẫu
    if not db.session.scalar(db.select(Category).limit(1)):
        # 1. Tạo nhiều danh mục
        c1 = Category(name="Lập trình")
        c2 = Category(name="Cơ sở dữ liệu")
        c3 = Category(name="Mạng & Bảo mật")
        c4 = Category(name="Trí tuệ nhân tạo")
        c5 = Category(name="Kỹ năng mềm")
        db.session.add_all([c1, c2, c3, c4, c5])
        db.session.commit()

        # 2. Tạo danh sách sách phong phú hơn
        books = [
            # Sách Lập trình (c1)
            Book(title="Lập trình Python cơ bản", author="Nguyễn Văn A", publisher="NXB Trẻ", publish_year=2023, price=95000, stock=30, category_id=c1.id),
            Book(title="Giáo trình Flask & Django", author="Miguel Grinberg", publisher="O'Reilly", publish_year=2022, price=150000, stock=20, category_id=c1.id),
            Book(title="Clean Code - Mã sạch", author="Robert C. Martin", publisher="NXB Bách Khoa", publish_year=2020, price=180000, stock=15, category_id=c1.id),
            Book(title="Cấu trúc dữ liệu & Giải thuật", author="Lê Minh", publisher="NXB ĐHQG", publish_year=2021, price=110000, stock=5, category_id=c1.id),
            Book(title="Làm chủ JavaScript", author="Trần JS", publisher="NXB Trẻ", publish_year=2024, price=125000, stock=0, category_id=c1.id), # Hết hàng

            # Sách Cơ sở dữ liệu (c2)
            Book(title="Nhập môn Cơ sở dữ liệu", author="Trần Văn B", publisher="NXB Giáo dục", publish_year=2022, price=85000, stock=40, category_id=c2.id),
            Book(title="Tối ưu hoá truy vấn SQL", author="Marcus Win", publisher="NXB CNTT", publish_year=2023, price=135000, stock=10, category_id=c2.id),

            # Sách Mạng & Bảo mật (c3)
            Book(title="Mạng máy tính căn bản", author="Lê Văn C", publisher="NXB Bách Khoa", publish_year=2019, price=90000, stock=12, category_id=c3.id),
            Book(title="Bảo mật thông tin hiện đại", author="Alice & Bob", publisher="Security Press", publish_year=2023, price=210000, stock=8, category_id=c3.id),

            # Sách AI (c4)
            Book(title="Trí tuệ nhân tạo (AI)", author="Nguyễn Trí", publisher="NXB Khoa học", publish_year=2024, price=195000, stock=25, category_id=c4.id),
            Book(title="Học Máy (Machine Learning)", author="Andrew Ng", publisher="Stanford", publish_year=2021, price=250000, stock=4, category_id=c4.id), # Sắp hết hàng

            # Sách Kỹ năng mềm (c5)
            Book(title="Kỹ năng giao tiếp cho IT", author="John Doe", publisher="NXB Tổng hợp", publish_year=2020, price=75000, stock=50, category_id=c5.id),
            Book(title="Quản lý thời gian hiệu quả", author="Brian Tracy", publisher="NXB Trẻ", publish_year=2018, price=80000, stock=3, category_id=c5.id), # Sắp hết hàng
        ]
        db.session.add_all(books)
        db.session.commit()
        print("Đã nạp bộ dữ liệu mẫu khổng lồ thành công!")

@app.context_processor
def inject_cart():
    return dict(cart_count=sum(session.get("cart", {}).values()))

# ============ KHÁCH HÀNG ============
@app.route("/")
@app.route("/books")
def shop():
    q = request.args.get("q", "")
    cat = request.args.get("cat", type=int)
    query = db.select(Book)
    if q: query = query.where(or_(Book.title.ilike(f"%{q}%"), Book.author.ilike(f"%{q}%")))
    if cat: query = query.where(Book.category_id == cat)
    books = db.session.execute(query).scalars().all()
    categories = db.session.execute(db.select(Category)).scalars().all()
    return render_template("shop.html", books=books, categories=categories, form=EmptyForm())

@app.route("/books/<int:id>")
def book_detail(id):
    book = db.get_or_404(Book, id)
    return render_template("book_detail.html", book=book, form=EmptyForm())

@app.route("/cart/add", methods=["POST"])
def add_to_cart():
    book_id = request.form.get("book_id")
    qty = int(request.form.get("qty", 1))
    book = db.get_or_404(Book, book_id)
    cart = session.get("cart", {})
    if cart.get(str(book.id), 0) + qty > book.stock:
        flash(f"Không đủ hàng. Chỉ còn {book.stock} cuốn.", "danger")
    else:
        cart[str(book.id)] = cart.get(str(book.id), 0) + qty
        session["cart"] = cart
        flash(f"Đã thêm vào giỏ hàng.", "success")
    return redirect(request.referrer or url_for('shop'))

@app.route("/cart")
def view_cart():
    cart = session.get("cart", {})
    items, total = [], 0
    for b_id, qty in cart.items():
        book = db.session.get(Book, int(b_id))
        if book:
            items.append({"book": book, "qty": qty, "thanh_tien": book.price * qty})
            total += book.price * qty
    return render_template("cart.html", items=items, total=total, form=EmptyForm())

@app.route("/cart/update", methods=["POST"])
def update_cart():
    b_id = request.form.get("book_id")
    action = request.form.get("action")
    cart = session.get("cart", {})
    if b_id in cart:
        if action == "increase": cart[b_id] += 1
        elif action == "decrease": 
            cart[b_id] -= 1
            if cart[b_id] <= 0: cart.pop(b_id)
        elif action == "remove": cart.pop(b_id)
        elif action == "clear": cart.clear()
        session["cart"] = cart
    return redirect(url_for('view_cart'))

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart = session.get("cart", {})
    if not cart:
        flash("Giỏ hàng rỗng!", "warning")
        return redirect(url_for('view_cart'))
    tam_tinh = sum(db.session.get(Book, int(k)).price * v for k, v in cart.items())
    phi_giao = 0 if tam_tinh >= 200000 else 20000
    form = CheckoutForm()
    if form.validate_on_submit():
        order = Order(
            customer_name=form.customer_name.data, customer_phone=form.customer_phone.data,
            shipping_address=form.shipping_address.data, payment_method=form.payment_method.data,
            total_amount=tam_tinh + phi_giao, shipping_fee=phi_giao
        )
        db.session.add(order)
        db.session.flush()
        for b_id, qty in cart.items():
            book = db.session.get(Book, int(b_id))
            db.session.add(OrderItem(order_id=order.id, book_id=book.id, quantity=qty, unit_price=book.price))
            book.stock -= qty
        db.session.add(OrderHistory(order_id=order.id, status="Chờ xác nhận"))
        db.session.commit()
        session.pop("cart", None)
        flash("Đặt hàng thành công!", "success")
        return render_template("order_success.html", order=order)
    return render_template("checkout.html", form=form, tam_tinh=tam_tinh, tong=tam_tinh+phi_giao)

# ============ QUẢN TRỊ ============
@app.route("/admin")
def admin_dashboard():
    t_books = db.session.scalar(db.select(func.count(Book.id))) or 0
    t_pending = db.session.scalar(db.select(func.count(Order.id)).where(Order.status == "Chờ xác nhận")) or 0
    sap_het = db.session.execute(db.select(Book).where(Book.stock <= 5)).scalars().all()
    orders = db.session.execute(db.select(Order).order_by(Order.id.desc()).limit(5)).scalars().all()
    return render_template("admin/dashboard.html", t_books=t_books, t_pending=t_pending, sap_het=sap_het, orders=orders)

@app.route("/admin/books")
def admin_books():
    books = db.session.execute(db.select(Book).order_by(Book.id.desc())).scalars().all()
    return render_template("admin/books.html", books=books, form=EmptyForm())

@app.route("/admin/books/new", methods=["GET", "POST"])
@app.route("/admin/books/<int:id>/edit", methods=["GET", "POST"])
def admin_book_form(id=None):
    book = db.session.get(Book, id) if id else None
    form = BookForm(obj=book)
    form.category_id.choices = [(c.id, c.name) for c in db.session.execute(db.select(Category)).scalars().all()]
    
    if form.validate_on_submit():
        if not book: 
            book = Book()
            db.session.add(book)
            
        # 1. Lưu lại tên ảnh hiện tại trước khi populate_obj ghi đè dữ liệu
        old_image = book.image_file 
        
        form.populate_obj(book)
        
        # 2. Xử lý ảnh tải lên
        f = form.image_file.data
        if f and hasattr(f, 'filename') and f.filename:
            filename = secure_filename(f.filename)
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            book.image_file = filename
        else:
            # Nếu người dùng không upload file mới thì giữ nguyên ảnh cũ
            book.image_file = old_image if old_image else 'default.jpg'
            
        db.session.commit()
        flash("Đã lưu sách.", "success")
        return redirect(url_for('admin_books'))
        
    return render_template("admin/book_form.html", form=form, book=book)

@app.route("/admin/books/<int:id>/delete", methods=["POST"])
def delete_book(id):
    book = db.get_or_404(Book, id)
    # Kiểm tra xem sách đã có trong đơn hàng nào chưa
    if book.order_items:
        flash("Không thể xoá sách đã nằm trong đơn hàng!", "danger")
    else:
        db.session.delete(book)
        db.session.commit()
        flash("Đã xoá sách thành công.", "success")
    return redirect(url_for('admin_books'))

@app.route("/admin/categories", methods=["GET", "POST"])
def admin_categories():
    form = CategoryForm()
    if form.validate_on_submit():
        db.session.add(Category(name=form.name.data))
        db.session.commit()
        return redirect(url_for('admin_categories'))
    stmt = db.select(Category, func.count(Book.id)).outerjoin(Book).group_by(Category.id)
    categories = db.session.execute(stmt).all()
    return render_template("admin/categories.html", categories=categories, form=form)

@app.route("/admin/orders")
def admin_orders():
    orders = db.session.execute(db.select(Order).order_by(Order.id.desc())).scalars().all()
    return render_template("admin/orders.html", orders=orders)

@app.route("/admin/orders/<int:id>", methods=["GET", "POST"])
def admin_order_detail(id):
    order = db.get_or_404(Order, id)
    form = EmptyForm()
    if form.validate_on_submit():
        new_status = request.form.get("status")
        order.status = new_status
        db.session.add(OrderHistory(order_id=order.id, status=new_status))
        if new_status == "Đã huỷ":
            for item in order.items: item.book.stock += item.quantity
        db.session.commit()
        flash("Cập nhật trạng thái thành công.", "success")
        return redirect(url_for('admin_order_detail', id=order.id))
    return render_template("admin/order_detail.html", order=order, form=form)

if __name__ == "__main__":
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    app.run(debug=True)