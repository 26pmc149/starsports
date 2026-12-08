from django.db import migrations
from django.utils.text import slugify


def backfill_catalogue(apps, schema_editor):
    Category = apps.get_model('store', 'Category')
    Jersey = apps.get_model('store', 'Jersey')
    ProductSize = apps.get_model('store', 'ProductSize')
    for jersey in Jersey.objects.all().iterator():
        category_name = (jersey.category or jersey.sport or '').strip()
        if category_name:
            base_slug = slugify(category_name) or 'category'
            slug = base_slug
            suffix = 2
            while Category.objects.exclude(name=category_name).filter(slug=slug).exists():
                slug = f'{base_slug}-{suffix}'
                suffix += 1
            category, _ = Category.objects.get_or_create(name=category_name, defaults={'slug': slug})
            Jersey.objects.filter(pk=jersey.pk).update(category_record_id=category.pk)
        if jersey.size:
            ProductSize.objects.get_or_create(
                jersey_id=jersey.pk,
                size=jersey.size,
                defaults={'stock': jersey.stock_quantity},
            )


class Migration(migrations.Migration):
    dependencies = [
        ('store', '0004_category_productsize_cartitem_size_orderitem_size_and_more'),
    ]

    operations = [
        migrations.RunPython(backfill_catalogue, migrations.RunPython.noop),
    ]
