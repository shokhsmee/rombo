from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.access.models import Role, RolePermission
from apps.access.registry import Pages
from apps.users.models import User

FULL = dict(can_view=True, can_create=True, can_update=True, can_delete=True)
EDIT = dict(can_view=True, can_create=True, can_update=True)
VIEW = dict(can_view=True)
MCP = dict(can_view=True, can_create=True, can_delete=True)

DEFAULT_ROLES = {
    "Administrator": ("Barcha sahifalarga to'liq ruxsat", {
        Pages.DASHBOARD: VIEW, Pages.PROJECTS: FULL, Pages.CLIENTS: FULL, Pages.CLIENT_MAP: VIEW,
        Pages.CONSTRUCTIONS: FULL, Pages.PROFILE_SYSTEMS: FULL,
        Pages.EMPLOYEES: FULL, Pages.USERS: FULL, Pages.ROLES: FULL, Pages.REFERENCES: FULL, Pages.PRICING: FULL,
        Pages.COMPANY: dict(can_view=True, can_update=True), Pages.PROCUREMENT: FULL, Pages.MRP: FULL,
        Pages.PURCHASE_APPROVE: dict(can_view=True, can_update=True), Pages.PURCHASE_ORDERS: FULL,
        Pages.GOODS_RECEIPTS: FULL, Pages.SUPPLIERS: FULL,
        Pages.CRM: FULL, Pages.TELEPHONY: FULL, Pages.TELEGRAM: FULL,
        Pages.ACCOUNTING: EDIT, Pages.ACCOUNTS: FULL, Pages.INVOICES: FULL, Pages.ACCOUNTING_REPORTS: VIEW,
        Pages.KASSA: EDIT, Pages.CASH_ORDERS: FULL, Pages.CASH_BOOK: VIEW,
        Pages.PAYMENT_REQUESTS: FULL, Pages.PAYMENT_APPROVE: dict(can_view=True, can_update=True),
        Pages.APPROVAL_STEPS: FULL,
        Pages.INVENTORY: FULL, Pages.STOCK: VIEW, Pages.PRODUCTS: FULL, Pages.WAREHOUSES: FULL,
        Pages.BOM: FULL, Pages.SHOP_FLOOR: FULL, Pages.SERVICE_REQUESTS: FULL, Pages.SERVICE_MASTERS: FULL,
        Pages.MCP: MCP, Pages.SPECS: VIEW, Pages.FIX_IDEAS: FULL,
    }),
    "Buxgalter": ("Jurnal, hisob-fakturalar, hisoblar rejasi, hisobotlar va kassa", {
        Pages.DASHBOARD: VIEW, Pages.PROJECTS: VIEW, Pages.CLIENTS: VIEW, Pages.COMPANY: dict(can_view=True, can_update=True),
        Pages.ACCOUNTING: EDIT, Pages.ACCOUNTS: FULL, Pages.INVOICES: FULL, Pages.ACCOUNTING_REPORTS: VIEW,
        Pages.KASSA: EDIT, Pages.CASH_ORDERS: FULL, Pages.CASH_BOOK: VIEW,
        Pages.PAYMENT_REQUESTS: FULL, Pages.PAYMENT_APPROVE: dict(can_view=True, can_update=True),
        Pages.INVENTORY: VIEW, Pages.STOCK: VIEW, Pages.PRODUCTS: VIEW,
    }),
    "Kassir": ("Kirim / chiqim orderlari va kassa kitobi", {
        Pages.DASHBOARD: VIEW, Pages.PROJECTS: VIEW, Pages.CLIENTS: VIEW, Pages.EMPLOYEES: VIEW,
        Pages.KASSA: VIEW, Pages.CASH_ORDERS: FULL, Pages.CASH_BOOK: VIEW,
        Pages.PAYMENT_REQUESTS: EDIT, Pages.PAYMENT_APPROVE: dict(can_view=True, can_update=True),
    }),
    "Savdo menejeri": ("Loyiha va mijozlar bilan ishlaydi", {
        Pages.DASHBOARD: VIEW, Pages.PROJECTS: EDIT, Pages.CLIENTS: EDIT, Pages.CLIENT_MAP: VIEW,
        Pages.CONSTRUCTIONS: FULL, Pages.PROFILE_SYSTEMS: VIEW,
        Pages.EMPLOYEES: VIEW, Pages.PRICING: VIEW, Pages.CRM: EDIT, Pages.TELEPHONY: VIEW, Pages.TELEGRAM: VIEW,
    }),
    "Ta'minotchi": ("Xaridlar bo'limi", {
        Pages.DASHBOARD: VIEW, Pages.PROJECTS: VIEW, Pages.PROCUREMENT: EDIT, Pages.PURCHASE_ORDERS: EDIT,
        Pages.GOODS_RECEIPTS: EDIT, Pages.SUPPLIERS: EDIT,
        Pages.PAYMENT_REQUESTS: dict(can_view=True, can_create=True),
        Pages.INVENTORY: VIEW, Pages.STOCK: VIEW, Pages.PRODUCTS: EDIT, Pages.MRP: VIEW, Pages.BOM: VIEW,
        Pages.CONSTRUCTIONS: VIEW,
    }),
    "Servis operatori": ("Servis arizalari va ustalar", {
        Pages.DASHBOARD: VIEW, Pages.PROJECTS: VIEW, Pages.CLIENTS: EDIT, Pages.EMPLOYEES: VIEW,
        Pages.SERVICE_REQUESTS: FULL, Pages.SERVICE_MASTERS: EDIT,
    }),
    "Omborchi": ("Ombor: kirim, chiqim, yetkazish, qoldiqlar", {
        Pages.DASHBOARD: VIEW, Pages.PROJECTS: VIEW, Pages.GOODS_RECEIPTS: EDIT, Pages.INVENTORY: FULL,
        Pages.STOCK: VIEW, Pages.PRODUCTS: EDIT, Pages.WAREHOUSES: dict(can_view=True, can_update=True),
        Pages.MRP: VIEW, Pages.BOM: VIEW,
    }),
    # also created by production/migrations/0002 for databases seeded before add-shop-floor
    "Sex ishchisi": ("Ish doskasi: navbat, boshlash / to'xtatish / tugatish", {
        Pages.SHOP_FLOOR: dict(can_view=True, can_update=True),
    }),
    # also created by specs/migrations/0002 for databases seeded before it existed
    "MCP tahlilchi": ("Claude orqali tizim va spetsifikatsiyalarni ko'radi, takliflar yozadi", {
        Pages.DASHBOARD: VIEW, Pages.MCP: MCP, Pages.SPECS: VIEW, Pages.FIX_IDEAS: EDIT,
    }),
}


class Command(BaseCommand):
    help = "Create default roles and the first superuser (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        for name, (desc, perms) in DEFAULT_ROLES.items():
            role, created = Role.objects.get_or_create(name=name, defaults={"description": desc,
                                                                            "is_system": True})
            if created:
                RolePermission.objects.bulk_create(
                    RolePermission(role=role, page_key=k, **v) for k, v in perms.items()
                )
        username = settings.SEED_ADMIN_USERNAME
        if not User.objects.filter(username=username).exists():
            User.objects.create_superuser(username=username, password=settings.SEED_ADMIN_PASSWORD,
                                          first_name="Tizim", last_name="administratori", email="")
        self.stdout.write(self.style.SUCCESS(f"seed ok — login: {username}"))
