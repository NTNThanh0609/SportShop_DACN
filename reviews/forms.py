from django import forms

from .models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "comment"]
        widgets = {
            "rating": forms.Select(attrs={"class": "review-input", "required": True}),
            "comment": forms.Textarea(
                attrs={
                    "class": "review-input",
                    "rows": 4,
                    "maxlength": 1000,
                    "minlength": 10,
                    "placeholder": "Chia sẻ trải nghiệm của bạn về sản phẩm...",
                    "required": True,
                }
            ),
        }

    def clean_comment(self):
        comment = self.cleaned_data["comment"].strip()
        if len(comment) < 10:
            raise forms.ValidationError("Vui lòng nhập ít nhất 10 ký tự.")
        return comment
