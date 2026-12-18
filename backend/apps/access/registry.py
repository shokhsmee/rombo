"""Single source of truth for every page (resource) the ERP exposes.

Adding a module? Add its page here. RolePermission rows reference `key`.
The frontend reads this list from GET /access/pages/ to build the role matrix,
and uses the same keys to hide menu items and buttons.

Keys are permanent identifiers: rename the label freely, never the key.
"""

from dataclasses import dataclass
from enum import StrEnum


class Action(StrEnum):
    VIEW = "view"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"


ALL_ACTIONS = (Action.VIEW, Action.CREATE, Action.UPDATE, Action.DELETE)
VIEW_ONLY = (Action.VIEW,)


@dataclass(frozen=True)
class PageDef:
    key: str
    label: str
    group: str
    actions: tuple[Action, ...] = ALL_ACTIONS
    planned: bool = False  # shown in the matrix so roles can be prepared before the module ships


class Pages:
    """Typed constants: views write `page_key = Pages.CLIENTS`, not the string."""

    DASHBOARD = "dashboard"
    PROJECTS = "projects"
    CLIENTS = "clients"
    CONSTRUCTIONS = "constructions"  # window constructor: drawings of a Loyiha
    PROFILE_SYSTEMS = "profile_systems"
    CRM = "crm"
    TELEPHONY = "telephony"
    TELEGRAM = "telegram"
    CLIENT_MAP = "client_map"
    PROCUREMENT = "procurement"  # purchase requests
    PURCHASE_APPROVE = "purchase_approve"
    PURCHASE_ORDERS = "purchase_orders"
    GOODS_RECEIPTS = "goods_receipts"
    SUPPLIERS = "suppliers"
    MRP = "mrp"
    BOM = "bom"
    SHOP_FLOOR = "shop_floor"  # Ish doskasi: workers' board (add-shop-floor)
    EMPLOYEES = "employees"
    USERS = "users"
    ROLES = "roles"
    REFERENCES = "references"
    PRICING = "pricing"
    COMPANY = "company"
    ACCOUNTING = "accounting"
    ACCOUNTS = "accounts"
    INVOICES = "invoices"
    ACCOUNTING_REPORTS = "accounting_reports"
    KASSA = "kassa"
    CASH_ORDERS = "cash_orders"
    CASH_BOOK = "cash_book"
    PAYMENT_REQUESTS = "payment_requests"
    PAYMENT_APPROVE = "payment_approve"
    APPROVAL_STEPS = "approval_steps"
    INVENTORY = "inventory"  # stock moves
    STOCK = "stock"
    PRODUCTS = "products"
    WAREHOUSES = "warehouses"
    OFFCUTS = "offcuts"  # profile offcuts kept from the Raskroy (add-profile-offcuts)
    SERVICE_REQUESTS = "service_requests"
    SERVICE_MASTERS = "service_masters"
    MCP = "mcp"  # Claude (MCP) tokens
    SPECS = "specs"  # OpenSpec browser
    FIX_IDEAS = "fix_ideas"


PAGES: tuple[PageDef, ...] = (
    PageDef(Pages.DASHBOARD, "Bosh sahifa", "Umumiy", VIEW_ONLY),
    PageDef(Pages.PROJECTS, "Loyihalar", "Savdo"),
    PageDef(Pages.CLIENTS, "Mijozlar", "Savdo"),
    PageDef(Pages.CONSTRUCTIONS, "Konstruksiyalar (chizma)", "Savdo"),
    PageDef(Pages.CRM, "Lidlar / voronka", "CRM"),
    PageDef(Pages.TELEPHONY, "Telefoniya", "CRM"),
    PageDef(Pages.TELEGRAM, "Telegram", "CRM"),
    PageDef(Pages.CLIENT_MAP, "Mijozlar xaritasi", "CRM", VIEW_ONLY),
    PageDef(Pages.PROCUREMENT, "Xarid so'rovlari", "Ta'minot"),
    PageDef(Pages.PURCHASE_APPROVE, "So'rovlarni tasdiqlash", "Ta'minot", (Action.VIEW, Action.UPDATE)),
    PageDef(Pages.PURCHASE_ORDERS, "Buyurtmalar", "Ta'minot"),
    PageDef(Pages.GOODS_RECEIPTS, "Kirim", "Ta'minot"),
    PageDef(Pages.SUPPLIERS, "Yetkazib beruvchilar", "Ta'minot"),
    PageDef(Pages.INVENTORY, "Ombor harakatlari", "Ombor"),
    PageDef(Pages.STOCK, "Qoldiqlar", "Ombor", VIEW_ONLY),
    PageDef(Pages.PRODUCTS, "Mahsulotlar", "Ombor"),
    PageDef(Pages.WAREHOUSES, "Omborlar", "Ombor", (Action.VIEW, Action.CREATE, Action.UPDATE, Action.DELETE)),
    PageDef(Pages.OFFCUTS, "Profil qoldiqlari", "Ombor"),
    PageDef(Pages.SERVICE_REQUESTS, "Servis arizalari", "Servis"),
    PageDef(Pages.SERVICE_MASTERS, "Ustalar", "Servis"),
    PageDef(Pages.BOM, "Tarkiblar (BOM)", "Ishlab chiqarish"),
    PageDef(Pages.MRP, "MRP — material rejalash", "Ishlab chiqarish", VIEW_ONLY),
    PageDef(Pages.SHOP_FLOOR, "Ish doskasi (sex)", "Ishlab chiqarish"),
    PageDef(Pages.ACCOUNTING, "Jurnal (o'tkazmalar)", "Buxgalteriya", (Action.VIEW, Action.CREATE, Action.UPDATE)),
    PageDef(Pages.INVOICES, "Hisob-fakturalar", "Buxgalteriya"),
    PageDef(Pages.ACCOUNTS, "Hisoblar rejasi, rollar, kurslar", "Buxgalteriya"),
    PageDef(Pages.ACCOUNTING_REPORTS, "Buxgalteriya hisobotlari", "Buxgalteriya", VIEW_ONLY),
    PageDef(Pages.KASSA, "Kassa va bank (hisoblar)", "Moliya", (Action.VIEW, Action.CREATE, Action.UPDATE)),
    PageDef(Pages.CASH_ORDERS, "Kirim / chiqim orderlari", "Moliya"),
    PageDef(Pages.CASH_BOOK, "Kassa kitobi", "Moliya", VIEW_ONLY),
    PageDef(Pages.PAYMENT_REQUESTS, "Pul so'rovlari", "Moliya"),
    PageDef(Pages.PAYMENT_APPROVE, "Pul so'rovlarini tasdiqlash", "Moliya", (Action.VIEW, Action.UPDATE)),
    PageDef(Pages.EMPLOYEES, "Xodimlar", "Xodimlar"),
    PageDef(Pages.USERS, "Foydalanuvchilar", "Sozlamalar"),
    PageDef(Pages.ROLES, "Rollar va ruxsatlar", "Sozlamalar"),
    PageDef(Pages.REFERENCES, "Ma'lumotnomalar", "Sozlamalar"),
    PageDef(Pages.PRICING, "Narxlar", "Sozlamalar"),
    PageDef(Pages.PROFILE_SYSTEMS, "Profil tizimlari", "Sozlamalar"),
    PageDef(Pages.COMPANY, "Kompaniya rekvizitlari", "Sozlamalar", (Action.VIEW, Action.UPDATE)),
    PageDef(Pages.APPROVAL_STEPS, "Tasdiqlash bosqichlari", "Sozlamalar"),
    PageDef(Pages.MCP, "Claude (MCP) ulanish", "Tizim", (Action.VIEW, Action.CREATE, Action.DELETE)),
    PageDef(Pages.SPECS, "Spetsifikatsiyalar", "Tizim", VIEW_ONLY),
    PageDef(Pages.FIX_IDEAS, "Takliflar", "Tizim"),
)

PAGE_BY_KEY = {p.key: p for p in PAGES}

assert {v for k, v in vars(Pages).items() if k.isupper()} == set(PAGE_BY_KEY), "Pages and PAGES out of sync"
