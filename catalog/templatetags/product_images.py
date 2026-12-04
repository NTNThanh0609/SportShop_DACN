
from pathlib import Path

from django import template
from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.utils.text import slugify

register = template.Library()

EXTENSIONS = ("webp", "jfif", "jpg", "jpeg", "png")


def find_color_image(slug, color):
    color = str(color or "")
    color = color.replace("đ", "d").replace("Đ", "D")
    filename = slugify(color)

    if not filename:
        return ""

    for ext in EXTENSIONS:
        path = f"images/products/{slug}/{filename}.{ext}"

        if finders.find(path):
            return static(path)

    return ""


@register.simple_tag
def product_photo(product, variant=None):
    if product is None:
        return ""

    slug = product.slug

    # Uu tien anh dung mau SKU
    if variant is not None:
        image = find_color_image(
            slug,
            getattr(variant, "option", "")
        )
        if image:
            return image

    # Thu anh cua cac SKU khac
    for item in product.variants.all():
        image = find_color_image(slug, item.option)
        if image:
            return image

    # Su dung anh dai dien neu co
    image_url = str(product.image_url or "").strip()

    if image_url:
        prefix = str(settings.STATIC_URL)

        if image_url.startswith(prefix):
            relative = image_url[len(prefix):].split("?")[0]

            if finders.find(relative):
                return static(relative)

        elif image_url.startswith(("http://", "https://", "/media/")):
            return image_url

    # Tim anh bat ky trong thu muc san pham
    roots = [Path(settings.BASE_DIR) / "static"]

    for folder in settings.STATICFILES_DIRS:
        roots.append(Path(folder))

    for root in roots:
        folder = root / "images" / "products" / slug

        if not folder.is_dir():
            continue

        for file in sorted(folder.iterdir()):
            if (
                file.is_file()
                and file.suffix.lower().lstrip(".") in EXTENSIONS
            ):
                relative = f"images/products/{slug}/{file.name}"

                if finders.find(relative):
                    return static(relative)

    return ""

@register.simple_tag
def product_card_image(product):
    image_url = str(product.image_url or "").strip()

    if image_url.startswith(settings.STATIC_URL):
        relative = image_url[len(settings.STATIC_URL):].split("?", 1)[0]

        if relative.lower().endswith(".webp"):
            thumbnail = relative[:-5] + "-card.webp"

            if finders.find(thumbnail):
                return static(thumbnail)

    return image_url
