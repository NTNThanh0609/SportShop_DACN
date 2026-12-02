from django import forms
from .models import Order


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['recipient_name', 'phone', 'address', 'note']
        widgets = {'note': forms.Textarea(attrs={'rows': 2})}

    def clean_phone(self):
        phone = ''.join(c for c in self.cleaned_data['phone'] if c.isdigit() or c == '+')
        if len(phone) < 9 or len(phone) > 15:
            raise forms.ValidationError('Số điện thoại phải có từ 9 đến 15 ký tự hợp lệ.')
        return phone
