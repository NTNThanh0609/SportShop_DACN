from django import forms
from .models import Order


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['recipient_name', 'phone', 'address', 'note', 'payment_method']
        widgets = {'note': forms.Textarea(attrs={'rows': 2}), 'payment_method': forms.RadioSelect()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Backwards compatibility: existing checkout POSTs without a method use COD.
        self.fields["payment_method"].required = False
        self.fields["payment_method"].initial = Order.PaymentMethod.COD

    def clean_payment_method(self):
        return self.cleaned_data.get("payment_method") or Order.PaymentMethod.COD

    def clean_phone(self):
        phone = ''.join(c for c in self.cleaned_data['phone'] if c.isdigit() or c == '+')
        if len(phone) < 9 or len(phone) > 15:
            raise forms.ValidationError('Số điện thoại phải có từ 9 đến 15 ký tự hợp lệ.')
        return phone
