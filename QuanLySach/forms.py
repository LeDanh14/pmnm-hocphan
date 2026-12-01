from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, RadioField, SubmitField, IntegerField, FloatField, SelectField
from wtforms.validators import DataRequired, Length, Email, Optional, Regexp, NumberRange

class EmptyForm(FlaskForm):
    submit = SubmitField('Xác nhận')

class CheckoutForm(FlaskForm):
    customer_name = StringField('Họ tên *', validators=[DataRequired()])
    customer_phone = StringField('Số điện thoại *', validators=[
        DataRequired(), Length(min=10, max=10), Regexp(r'^0\d{9}$')
    ])
    customer_email = StringField('Email', validators=[Optional(), Email()])
    shipping_address = TextAreaField('Địa chỉ giao hàng *', validators=[DataRequired()])
    notes = TextAreaField('Ghi chú')
    payment_method = RadioField('Thanh toán', choices=[('Tiền mặt', 'Tiền mặt khi nhận hàng'), ('Chuyển khoản', 'Chuyển khoản')], default='Tiền mặt')
    submit = SubmitField('Xác nhận đặt hàng')

class BookForm(FlaskForm):
    title = StringField('Tên sách *', validators=[DataRequired()])
    author = StringField('Tác giả *', validators=[DataRequired()])
    category_id = SelectField('Danh mục *', coerce=int, validators=[DataRequired()])
    publisher = StringField('Nhà xuất bản')
    publish_year = IntegerField('Năm xuất bản', validators=[Optional(), NumberRange(min=1900, max=2024)])
    price = FloatField('Giá (đồng) *', validators=[DataRequired(), NumberRange(min=1000)])
    stock = IntegerField('Tồn kho *', validators=[DataRequired(), NumberRange(min=0)])
    description = TextAreaField('Mô tả')
    image_file = FileField('Ảnh bìa', validators=[FileAllowed(['jpg', 'png', 'webp'])])
    submit = SubmitField('Lưu')

class CategoryForm(FlaskForm):
    name = StringField('Tên danh mục *', validators=[DataRequired()])
    submit = SubmitField('Thêm')