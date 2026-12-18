from django.db import migrations

STATIONS = ["Kesish", "Armirlash", "Payvandlash", "Tozalash", "Furnitura", "Oynalash", "Qadoqlash"]

FULL = dict(can_view=True, can_create=True, can_update=True, can_delete=True)
WORKER = "Sex ishchisi"
WORKER_PERMS = {"shop_floor": dict(can_view=True, can_update=True)}


def seed(apps, schema_editor):
    """The PVC line (design D3), and — for databases seeded before add-shop-floor — the worker role and the
    Administrator's right. Fresh databases get the same roles from `manage.py seed` (get_or_create both ways)."""
    Workstation = apps.get_model("production", "Workstation")
    if not Workstation.objects.exists():
        Workstation.objects.bulk_create(Workstation(name=n, sort_order=(i + 1) * 10) for i, n in enumerate(STATIONS))

    Role = apps.get_model("access", "Role")
    RolePermission = apps.get_model("access", "RolePermission")
    admin = Role.objects.filter(name="Administrator").first()
    if admin is not None:
        RolePermission.objects.update_or_create(role=admin, page_key="shop_floor", defaults=FULL)
    if Role.objects.exists():
        role, created = Role.objects.get_or_create(
            name=WORKER, defaults={"description": "Ish doskasi: navbat, boshlash / to'xtatish / tugatish",
                                   "is_system": True})
        if created:
            RolePermission.objects.bulk_create(RolePermission(role=role, page_key=k, **v)
                                               for k, v in WORKER_PERMS.items())


class Migration(migrations.Migration):
    dependencies = [
        ("access", "0002_initial"),
        ("production", "0001_initial"),
    ]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
