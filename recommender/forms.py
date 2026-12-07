from django import forms

CATEGORIES = [
    ('racket', 'Vợt cầu lông'),
    ('shoes', 'Giày đá bóng'),
    ('volleyball-shoes', 'Giày bóng chuyền'),
    ('badminton-shoes', 'Giày cầu lông'),
]
LEVELS = [('', 'Không ưu tiên'), ('beginner', 'Mới chơi'), ('intermediate', 'Trung bình'), ('advanced', 'Nâng cao')]
PURPOSES = [('', 'Không ưu tiên'), ('practice', 'Tập luyện'), ('attack', 'Ưu tiên tấn công'), ('control', 'Ưu tiên kiểm soát')]
# Giay da bong: giu nguyen TF, FG, IC.
SURFACES = [
    ('', 'Chọn loại sân'),
    ('TF', 'Sân cỏ nhân tạo (TF)'),
    ('AG', 'Cỏ nhân tạo sợi dài (AG)'),
    ('MG', 'Đa mặt sân phù hợp đế MG'),
    ('FG', 'Sân cỏ tự nhiên (FG)'),
    ('IC', 'Sân trong nhà (IC)'),
]

# Giay bong chuyen va giay cau long: 2 loai san rieng.

INDOOR_SHOE_SURFACES = [
    ('', 'Chọn loại sân'),
    ('IC', 'Sân trong nhà (IC)'),
    ('PVC_WOOD', 'Thảm PVC, sàn gỗ'),
    ('CONCRETE', 'Sân bê tông'),
]

COLLARS = [('', 'Không ưu tiên'), ('low', 'Cổ thấp'), ('high', 'Cổ cao')]
MATERIALS = [('', 'Không ưu tiên'), ('synthetic', 'Da tổng hợp'), ('leather', 'Da tự nhiên'), ('knit', 'Vải dệt')]


class RecommendForm(forms.Form):
    kind = forms.ChoiceField(label='Loại sản phẩm', choices=CATEGORIES)
    budget = forms.IntegerField(label='Ngân sách tối đa (VNĐ)', min_value=1, max_value=100000000)
    level = forms.ChoiceField(label='Trình độ', choices=LEVELS, required=False)
    purpose = forms.ChoiceField(label='Mục đích', choices=PURPOSES, required=False)
    size = forms.ChoiceField(label='Cỡ giày', choices=[('', 'Chọn cỡ')] + [(str(n), str(n)) for n in range(37, 47)], required=False)
    surface = forms.ChoiceField(label='Loại sân', choices=SURFACES, required=False)
    collar = forms.ChoiceField(label='Kiểu cổ', choices=COLLARS, required=False)
    material = forms.ChoiceField(label='Chất liệu', choices=MATERIALS, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        kind = self.data.get('kind') if self.is_bound else self.initial.get('kind', 'racket')
        if kind in ('volleyball-shoes', 'badminton-shoes'):
            self.fields['surface'].choices = INDOOR_SHOE_SURFACES

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('kind') in ('shoes', 'volleyball-shoes', 'badminton-shoes'):
            for field in ('size', 'surface'):
                if not cleaned.get(field):
                    self.add_error(field, 'Đây là điều kiện bắt buộc với giày thể thao.')
        return cleaned
