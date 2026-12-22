STATUS_LABELS = {
    'pending': 'در انتظار پرداخت',
    'paid': 'پرداخت شده',
    'shipped': 'ارسال شده',
    'completed': 'تکمیل شده',
    'cancelled': 'لغو شده',
}

STATUS_ICONS = {
    'pending': 'bi-hourglass-split',
    'paid': 'bi-check-circle',
    'shipped': 'bi-truck',
    'completed': 'bi-patch-check',
    'cancelled': 'bi-x-circle',
}

VALID_STATUSES = list(STATUS_LABELS)

STOCK_HELD_STATUSES = {'paid', 'shipped', 'completed'}

IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.gif'}

USERNAME_TAKEN = 'این نام کاربری قبلاً ثبت شده است'

INVALID_NUMBER = 'قیمت و موجودی باید عدد معتبر و مثبت باشد'
