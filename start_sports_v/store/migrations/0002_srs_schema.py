# Generated manually for the SRS schema additions and legacy cart tables.

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


def ensure_schema(apps, schema_editor):
    connection = schema_editor.connection
    introspection = connection.introspection
    cursor = connection.cursor()

    def columns(table):
        return {column.name for column in introspection.get_table_description(cursor, table)}

    def add_column(table, name, definition):
        if name not in columns(table):
            schema_editor.execute(f'ALTER TABLE "{table}" ADD COLUMN "{name}" {definition}')

    jersey = 'store_jersey'
    for name, definition in {
        'league': 'varchar(100) NOT NULL DEFAULT \'\'',
        'player': 'varchar(100) NOT NULL DEFAULT \'\'',
        'category': 'varchar(100) NOT NULL DEFAULT \'\'',
        'jersey_type': 'varchar(50) NOT NULL DEFAULT \'\'',
        'is_active': 'bool NOT NULL DEFAULT 1',
        'image_url': 'varchar(200) NOT NULL DEFAULT \'\'',
        'updated_at': 'datetime NULL',
    }.items():
        add_column(jersey, name, definition)

    if 'created_at' not in columns(jersey):
        add_column(jersey, 'created_at', 'datetime NULL')

    add_column('store_customization', 'created_at', 'datetime NULL')
    add_column('store_order', 'order_number', 'varchar(30) NULL')
    add_column('store_order', 'updated_at', 'datetime NULL')
    add_column('store_payment', 'transaction_reference', 'varchar(100) NOT NULL DEFAULT \'\'')
    add_column('store_payment', 'paid_at', 'datetime NULL')
    add_column('store_payment', 'created_at', 'datetime NULL')

    if 'store_jerseyvariant' not in introspection.table_names():
        schema_editor.execute('''
            CREATE TABLE "store_jerseyvariant" (
                "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
                "sku" varchar(50) NOT NULL UNIQUE,
                "size" varchar(10) NOT NULL,
                "color" varchar(40) NOT NULL,
                "price" decimal NULL,
                "stock_quantity" integer unsigned NOT NULL,
                "is_active" bool NOT NULL,
                "jersey_id" bigint NOT NULL REFERENCES "store_jersey" ("id") DEFERRABLE INITIALLY DEFERRED
            )
        ''')
        schema_editor.execute('CREATE INDEX "store_jerseyvariant_jersey_id_idx" ON "store_jerseyvariant" ("jersey_id")')
        schema_editor.execute('CREATE UNIQUE INDEX "unique_jersey_variant" ON "store_jerseyvariant" ("jersey_id", "size", "color")')

    if 'store_cart' not in introspection.table_names():
        schema_editor.execute('''
            CREATE TABLE "store_cart" (
                "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
                "updated_at" datetime NOT NULL,
                "session_key" varchar(40) NOT NULL DEFAULT '',
                "user_id" bigint NULL UNIQUE REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED
            )
        ''')
        schema_editor.execute('CREATE INDEX "store_cart_session_key_idx" ON "store_cart" ("session_key")')

    cart_columns = columns('store_cart')
    if 'session_key' not in cart_columns:
        add_column('store_cart', 'session_key', 'varchar(40) NOT NULL DEFAULT \'\'')

    if 'store_cartitem' not in introspection.table_names():
        schema_editor.execute('''
            CREATE TABLE "store_cartitem" (
                "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
                "quantity" integer unsigned NOT NULL,
                "unit_price" decimal NOT NULL,
                "added_at" datetime NULL,
                "cart_id" bigint NOT NULL REFERENCES "store_cart" ("id") DEFERRABLE INITIALLY DEFERRED,
                "customization_id" bigint NULL REFERENCES "store_customization" ("id") DEFERRABLE INITIALLY DEFERRED,
                "jersey_id" bigint NOT NULL REFERENCES "store_jersey" ("id") DEFERRABLE INITIALLY DEFERRED,
                "variant_id" bigint NULL REFERENCES "store_jerseyvariant" ("id") DEFERRABLE INITIALLY DEFERRED
            )
        ''')
        schema_editor.execute('CREATE INDEX "store_cartitem_cart_id_idx" ON "store_cartitem" ("cart_id")')

    add_column('store_cartitem', 'unit_price', 'decimal NOT NULL DEFAULT 0')
    add_column('store_cartitem', 'added_at', 'datetime NULL')
    if 'variant_id' not in columns('store_cartitem'):
        add_column('store_cartitem', 'variant_id', 'bigint NULL REFERENCES "store_jerseyvariant" ("id") DEFERRABLE INITIALLY DEFERRED')

    if 'variant_id' not in columns('store_orderitem'):
        add_column('store_orderitem', 'variant_id', 'bigint NULL REFERENCES "store_jerseyvariant" ("id") DEFERRABLE INITIALLY DEFERRED')

    for table, column in (
        ('store_jersey', 'created_at'),
        ('store_jersey', 'updated_at'),
        ('store_customization', 'created_at'),
        ('store_order', 'updated_at'),
        ('store_payment', 'created_at'),
        ('store_cartitem', 'added_at'),
    ):
        schema_editor.execute(f'UPDATE "{table}" SET "{column}" = CURRENT_TIMESTAMP WHERE "{column}" IS NULL')

    schema_editor.execute('CREATE UNIQUE INDEX IF NOT EXISTS "store_order_order_number_unique" ON "store_order" ("order_number")')


def reverse_schema(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('store', '0001_initial'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[migrations.RunPython(ensure_schema, reverse_schema)],
            state_operations=[
                migrations.AddField('jersey', 'league', models.CharField(blank=True, max_length=100)),
                migrations.AddField('jersey', 'player', models.CharField(blank=True, max_length=100)),
                migrations.AddField('jersey', 'category', models.CharField(blank=True, max_length=100)),
                migrations.AddField('jersey', 'jersey_type', models.CharField(blank=True, max_length=50)),
                migrations.AddField('jersey', 'is_active', models.BooleanField(default=True)),
                migrations.AddField('jersey', 'image_url', models.URLField(blank=True)),
                migrations.AddField('jersey', 'created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                migrations.AddField('jersey', 'updated_at', models.DateTimeField(auto_now=True)),
                migrations.CreateModel(
                    name='JerseyVariant',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('sku', models.CharField(max_length=50, unique=True)),
                        ('size', models.CharField(max_length=10)),
                        ('color', models.CharField(blank=True, max_length=40)),
                        ('price', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True)),
                        ('stock_quantity', models.PositiveIntegerField(default=0)),
                        ('is_active', models.BooleanField(default=True)),
                        ('jersey', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='variants', to='store.jersey')),
                    ],
                    options={'ordering': ['size', 'color']},
                ),
                migrations.AddConstraint('jerseyvariant', models.UniqueConstraint(fields=('jersey', 'size', 'color'), name='unique_jersey_variant')),
                migrations.AddField('customization', 'created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                migrations.CreateModel(
                    name='Cart',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('session_key', models.CharField(blank=True, db_index=True, max_length=40)),
                        ('updated_at', models.DateTimeField(auto_now=True)),
                        ('user', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='cart', to=settings.AUTH_USER_MODEL)),
                    ],
                ),
                migrations.CreateModel(
                    name='CartItem',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('quantity', models.PositiveIntegerField(default=1)),
                        ('unit_price', models.DecimalField(decimal_places=2, max_digits=8)),
                        ('added_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                        ('cart', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='store.cart')),
                        ('customization', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='store.customization')),
                        ('jersey', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='store.jersey')),
                        ('variant', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='store.jerseyvariant')),
                    ],
                ),
                migrations.AddField('order', 'order_number', models.CharField(blank=True, max_length=30, null=True, unique=True)),
                migrations.AddField('order', 'updated_at', models.DateTimeField(auto_now=True)),
                migrations.AddField('orderitem', 'variant', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='store.jerseyvariant')),
                migrations.AddField('payment', 'transaction_reference', models.CharField(blank=True, max_length=100)),
                migrations.AddField('payment', 'paid_at', models.DateTimeField(blank=True, null=True)),
                migrations.AddField('payment', 'created_at', models.DateTimeField(default=django.utils.timezone.now, editable=False)),
            ],
        ),
    ]
