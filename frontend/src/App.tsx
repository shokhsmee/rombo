import { lazy, Suspense, type ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { OfficeOnly, RequireAuth, RequirePage } from "@/auth/Guards";
import { Shell } from "@/components/Shell";
import { RoleFormPage } from "@/modules/access/RoleFormPage";
import { RolesListPage } from "@/modules/access/RolesListPage";
import { LoginPage } from "@/modules/auth/LoginPage";
import { ClientFormPage } from "@/modules/clients/ClientFormPage";
import { ClientMapPage } from "@/modules/clients/ClientMapPage";
import { ClientsListPage } from "@/modules/clients/ClientsListPage";
import { DashboardPage } from "@/modules/dashboard/DashboardPage";
import { EmployeeFormPage } from "@/modules/employees/EmployeeFormPage";
import { EmployeesListPage } from "@/modules/employees/EmployeesListPage";
import { ProjectFormPage } from "@/modules/projects/ProjectFormPage";
import { ProjectsListPage } from "@/modules/projects/ProjectsListPage";
import { CalcPage } from "@/modules/projects/CalcPage";
import { ContractPrint } from "@/modules/projects/print/ContractPrint";
import { OrderPrint } from "@/modules/procurement/print/OrderPrint";
import { InvoicePrint } from "@/modules/projects/print/InvoicePrint";
import { PAGE_MASTERS, PAGE_REQUESTS } from "@/modules/maintenance/labels";
import { CompanyPage } from "@/modules/company/CompanyPage";
import { PriceListFormPage } from "@/modules/pricing/PriceListFormPage";
import { PriceListsPage } from "@/modules/pricing/PriceListsPage";
import { ReferencesPage } from "@/modules/references/ReferencesPage";
import { UserFormPage } from "@/modules/users/UserFormPage";
import { UsersListPage } from "@/modules/users/UsersListPage";

// Bigger pages that most visits never open load on demand.
const AnalyticsPage = lazy(() => import("@/modules/crm/AnalyticsPage").then((m) => ({ default: m.AnalyticsPage })));
const CrmSettingsPage = lazy(() => import("@/modules/crm/SettingsPage").then((m) => ({ default: m.CrmSettingsPage })));
const TelegramPage = lazy(() => import("@/modules/telegram/TelegramPage").then((m) => ({ default: m.TelegramPage })));
const TelephonySettingsPage = lazy(() => import("@/modules/telephony/SettingsPage").then((m) => ({ default: m.TelephonySettingsPage })));
const BoardPage = lazy(() => import("@/modules/crm/BoardPage").then((m) => ({ default: m.BoardPage })));
const LeadFormPage = lazy(() => import("@/modules/crm/LeadFormPage").then((m) => ({ default: m.LeadFormPage })));
const CallsPage = lazy(() => import("@/modules/telephony/CallsPage").then((m) => ({ default: m.CallsPage })));
const RequestsListPage = lazy(() => import("@/modules/procurement/RequestsListPage").then((m) => ({ default: m.RequestsListPage })));
const RequestFormPage = lazy(() => import("@/modules/procurement/RequestFormPage").then((m) => ({ default: m.RequestFormPage })));
const OrdersListPage = lazy(() => import("@/modules/procurement/OrdersListPage").then((m) => ({ default: m.OrdersListPage })));
const OrderFormPage = lazy(() => import("@/modules/procurement/OrderFormPage").then((m) => ({ default: m.OrderFormPage })));
const ReceiptsListPage = lazy(() => import("@/modules/procurement/ReceiptsListPage").then((m) => ({ default: m.ReceiptsListPage })));
const ReceiptFormPage = lazy(() => import("@/modules/procurement/ReceiptFormPage").then((m) => ({ default: m.ReceiptFormPage })));
const SuppliersListPage = lazy(() => import("@/modules/procurement/SuppliersListPage").then((m) => ({ default: m.SuppliersListPage })));
const SupplierFormPage = lazy(() => import("@/modules/procurement/SupplierFormPage").then((m) => ({ default: m.SupplierFormPage })));
const JournalListPage = lazy(() => import("@/modules/accounting/JournalListPage").then((m) => ({ default: m.JournalListPage })));
const EntryPage = lazy(() => import("@/modules/accounting/EntryPage").then((m) => ({ default: m.EntryPage })));
const AccountsPage = lazy(() => import("@/modules/accounting/AccountsPage").then((m) => ({ default: m.AccountsPage })));
const InvoicesListPage = lazy(() => import("@/modules/accounting/InvoicesListPage").then((m) => ({ default: m.InvoicesListPage })));
const InvoiceFormPage = lazy(() => import("@/modules/accounting/InvoiceFormPage").then((m) => ({ default: m.InvoiceFormPage })));
const ReportsPage = lazy(() => import("@/modules/accounting/ReportsPage").then((m) => ({ default: m.ReportsPage })));
const ReconciliationPrint = lazy(() => import("@/modules/accounting/print/ReconciliationPrint").then((m) => ({ default: m.ReconciliationPrint })));
const KassaPage = lazy(() => import("@/modules/kassa/KassaPage").then((m) => ({ default: m.KassaPage })));
const CashOrdersListPage = lazy(() => import("@/modules/kassa/CashOrdersListPage").then((m) => ({ default: m.CashOrdersListPage })));
const CashOrderFormPage = lazy(() => import("@/modules/kassa/CashOrderFormPage").then((m) => ({ default: m.CashOrderFormPage })));
const CashBookPage = lazy(() => import("@/modules/kassa/CashBookPage").then((m) => ({ default: m.CashBookPage })));
const PaymentRequestsListPage = lazy(() => import("@/modules/kassa/PaymentRequestsListPage").then((m) => ({ default: m.PaymentRequestsListPage })));
const PaymentRequestFormPage = lazy(() => import("@/modules/kassa/PaymentRequestFormPage").then((m) => ({ default: m.PaymentRequestFormPage })));
const ApprovalStepsPage = lazy(() => import("@/modules/procurement/ApprovalStepsPage").then((m) => ({ default: m.ApprovalStepsPage })));
const CashOrderPrint = lazy(() => import("@/modules/kassa/print/CashOrderPrint").then((m) => ({ default: m.CashOrderPrint })));
const MovesListPage = lazy(() => import("@/modules/inventory/MovesListPage").then((m) => ({ default: m.MovesListPage })));
const MoveFormPage = lazy(() => import("@/modules/inventory/MoveFormPage").then((m) => ({ default: m.MoveFormPage })));
const StockPage = lazy(() => import("@/modules/inventory/StockPage").then((m) => ({ default: m.StockPage })));
const ProductsListPage = lazy(() => import("@/modules/inventory/ProductsListPage").then((m) => ({ default: m.ProductsListPage })));
const ProductFormPage = lazy(() => import("@/modules/inventory/ProductFormPage").then((m) => ({ default: m.ProductFormPage })));
const WarehousesPage = lazy(() => import("@/modules/inventory/WarehousesPage").then((m) => ({ default: m.WarehousesPage })));
const BomsListPage = lazy(() => import("@/modules/mrp/BomsListPage").then((m) => ({ default: m.BomsListPage })));
const BomFormPage = lazy(() => import("@/modules/mrp/BomFormPage").then((m) => ({ default: m.BomFormPage })));
const ShopFloorPage = lazy(() => import("@/modules/production/ShopFloorPage").then((m) => ({ default: m.ShopFloorPage })));
const MrpPage = lazy(() => import("@/modules/mrp/MrpPage").then((m) => ({ default: m.MrpPage })));
const ServiceRequestsListPage = lazy(() => import("@/modules/maintenance/RequestsListPage").then((m) => ({ default: m.RequestsListPage })));
const ServiceRequestFormPage = lazy(() => import("@/modules/maintenance/RequestFormPage").then((m) => ({ default: m.RequestFormPage })));
const ServiceMastersListPage = lazy(() => import("@/modules/maintenance/MastersListPage").then((m) => ({ default: m.MastersListPage })));
const ServiceMasterFormPage = lazy(() => import("@/modules/maintenance/MasterFormPage").then((m) => ({ default: m.MasterFormPage })));
const ConstructionEditorPage = lazy(() => import("@/modules/konstruktor/ConstructionEditorPage").then((m) => ({ default: m.ConstructionEditorPage })));
const DrawingsListPage = lazy(() => import("@/modules/konstruktor/DrawingsListPage").then((m) => ({ default: m.DrawingsListPage })));
const OffcutsPage = lazy(() => import("@/modules/konstruktor/OffcutsPage").then((m) => ({ default: m.OffcutsPage })));
const CutPlanPrint = lazy(() => import("@/modules/konstruktor/CutPlanPrint").then((m) => ({ default: m.CutPlanPrint })));
const CutPlanPage = lazy(() => import("@/modules/konstruktor/CutPlanPage").then((m) => ({ default: m.CutPlanPage })));
const GuidePage = lazy(() => import("@/modules/guide/GuidePage").then((m) => ({ default: m.GuidePage })));
const SettingsHomePage = lazy(() => import("@/modules/settings/SettingsHomePage").then((m) => ({ default: m.SettingsHomePage })));
const ProfileSystemsListPage = lazy(() => import("@/modules/konstruktor/ProfileSystemsListPage").then((m) => ({ default: m.ProfileSystemsListPage })));
const WorkstationsListPage = lazy(() => import("@/modules/production/WorkstationsListPage").then((m) => ({ default: m.WorkstationsListPage })));
const WorkstationFormPage = lazy(() => import("@/modules/production/WorkstationFormPage").then((m) => ({ default: m.WorkstationFormPage })));
const ProfileSystemFormPage = lazy(() => import("@/modules/konstruktor/ProfileSystemFormPage").then((m) => ({ default: m.ProfileSystemFormPage })));
const OfferPrint = lazy(() => import("@/modules/konstruktor/OfferPrint").then((m) => ({ default: m.OfferPrint })));
const McpPage = lazy(() => import("@/modules/mcp/McpPage").then((m) => ({ default: m.McpPage })));
const SpecsPage = lazy(() => import("@/modules/specs/SpecsPage").then((m) => ({ default: m.SpecsPage })));
const IdeasListPage = lazy(() => import("@/modules/specs/IdeasListPage").then((m) => ({ default: m.IdeasListPage })));
const IdeaFormPage = lazy(() => import("@/modules/specs/IdeaFormPage").then((m) => ({ default: m.IdeaFormPage })));
const Later = ({ children }: { children: ReactNode }) => <Suspense fallback={null}>{children}</Suspense>;

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      {/* paper documents: no app chrome, opened in a new tab and printed to PDF */}
      <Route path="/print/projects/:id/calcs/:calcId" element={<RequireAuth><RequirePage page="projects"><InvoicePrint /></RequirePage></RequireAuth>} />
      <Route path="/print/projects/:id/contract" element={<RequireAuth><RequirePage page="projects"><ContractPrint /></RequirePage></RequireAuth>} />
      <Route path="/print/procurement/orders/:id" element={<RequireAuth><RequirePage page="purchase_orders"><OrderPrint /></RequirePage></RequireAuth>} />
      <Route path="/print/accounting/reconciliation" element={<RequireAuth><RequirePage page="accounting_reports"><Later><ReconciliationPrint /></Later></RequirePage></RequireAuth>} />
      <Route path="/print/projects/:id/cut-plan" element={<RequireAuth><RequirePage page="constructions"><Later><CutPlanPrint /></Later></RequirePage></RequireAuth>} />
      <Route path="/print/projects/:id/variants" element={<RequireAuth><RequirePage page="constructions"><RequirePage page="projects"><Later><OfferPrint /></Later></RequirePage></RequirePage></RequireAuth>} />
      <Route path="/print/kassa/orders/:id" element={<RequireAuth><RequirePage page="cash_orders"><Later><CashOrderPrint /></Later></RequirePage></RequireAuth>} />
      {/* Ish doskasi: the workers' board in its own minimal frame (add-shop-floor); it checks the switch itself */}
      <Route path="/shop-floor" element={<RequireAuth><Later><ShopFloorPage /></Later></RequireAuth>} />
      <Route element={<RequireAuth><OfficeOnly><Shell /></OfficeOnly></RequireAuth>}>
        <Route index element={<DashboardPage />} />

        <Route path="projects" element={<RequirePage page="projects"><ProjectsListPage /></RequirePage>} />
        <Route path="projects/:id" element={<RequirePage page="projects"><ProjectFormPage /></RequirePage>} />
        <Route path="projects/:id/calcs/:calcId" element={<RequirePage page="projects"><CalcPage /></RequirePage>} />
        <Route path="projects/:id/constructions/:cid" element={<RequirePage page="constructions"><Later><ConstructionEditorPage /></Later></RequirePage>} />
        <Route path="drawings" element={<RequirePage page="constructions"><Later><DrawingsListPage /></Later></RequirePage>} />
        <Route path="projects/:id/cut-plan" element={<RequirePage page="constructions"><Later><CutPlanPage /></Later></RequirePage>} />

        <Route path="clients" element={<RequirePage page="clients"><ClientsListPage /></RequirePage>} />
        <Route path="clients/:id" element={<RequirePage page="clients"><ClientFormPage /></RequirePage>} />

        <Route path="crm" element={<RequirePage page="crm"><Later><BoardPage /></Later></RequirePage>} />
        <Route path="crm/leads/:id" element={<RequirePage page="crm"><Later><LeadFormPage /></Later></RequirePage>} />
        <Route path="crm/analytics" element={<RequirePage page="crm"><Later><AnalyticsPage /></Later></RequirePage>} />
        <Route path="crm/settings" element={<RequirePage page="crm"><Later><CrmSettingsPage /></Later></RequirePage>} />
        <Route path="telegram" element={<RequirePage page="telegram"><Later><TelegramPage tab="chats" /></Later></RequirePage>} />
        <Route path="telegram/accounts" element={<RequirePage page="telegram"><Later><TelegramPage tab="accounts" /></Later></RequirePage>} />
        <Route path="telephony" element={<RequirePage page="telephony"><Later><CallsPage /></Later></RequirePage>} />
        <Route path="telephony/settings" element={<RequirePage page="telephony"><Later><TelephonySettingsPage /></Later></RequirePage>} />
        <Route path="crm/map" element={<RequirePage page="client_map"><RequirePage page="clients"><ClientMapPage /></RequirePage></RequirePage>} />

        <Route path="procurement/requests" element={<RequirePage page="procurement"><Later><RequestsListPage /></Later></RequirePage>} />
        <Route path="procurement/requests/:id" element={<RequirePage page="procurement"><Later><RequestFormPage /></Later></RequirePage>} />
        <Route path="procurement/orders" element={<RequirePage page="purchase_orders"><Later><OrdersListPage /></Later></RequirePage>} />
        <Route path="procurement/orders/:id" element={<RequirePage page="purchase_orders"><Later><OrderFormPage /></Later></RequirePage>} />
        <Route path="procurement/receipts" element={<RequirePage page="goods_receipts"><Later><ReceiptsListPage /></Later></RequirePage>} />
        <Route path="procurement/receipts/:id" element={<RequirePage page="goods_receipts"><Later><ReceiptFormPage /></Later></RequirePage>} />
        <Route path="procurement/suppliers" element={<RequirePage page="suppliers"><Later><SuppliersListPage /></Later></RequirePage>} />
        <Route path="procurement/suppliers/:id" element={<RequirePage page="suppliers"><Later><SupplierFormPage /></Later></RequirePage>} />
        <Route path="inventory" element={<Navigate to="/inventory/moves" replace />} />
        <Route path="inventory/moves" element={<RequirePage page="inventory"><Later><MovesListPage /></Later></RequirePage>} />
        <Route path="inventory/moves/:id" element={<RequirePage page="inventory"><Later><MoveFormPage /></Later></RequirePage>} />
        <Route path="inventory/stock" element={<RequirePage page="stock"><Later><StockPage /></Later></RequirePage>} />
        <Route path="inventory/products" element={<RequirePage page="products"><Later><ProductsListPage /></Later></RequirePage>} />
        <Route path="inventory/products/:id" element={<RequirePage page="products"><Later><ProductFormPage /></Later></RequirePage>} />
        <Route path="inventory/warehouses" element={<RequirePage page="warehouses"><Later><WarehousesPage /></Later></RequirePage>} />
        <Route path="inventory/offcuts" element={<RequirePage page="offcuts"><Later><OffcutsPage /></Later></RequirePage>} />
        <Route path="mrp" element={<RequirePage page="mrp"><Later><MrpPage /></Later></RequirePage>} />
        <Route path="mrp/boms" element={<RequirePage page="bom"><Later><BomsListPage /></Later></RequirePage>} />
        <Route path="mrp/boms/:id" element={<RequirePage page="bom"><Later><BomFormPage /></Later></RequirePage>} />
        <Route path="accounting" element={<RequirePage page="accounting"><Later><JournalListPage /></Later></RequirePage>} />
        <Route path="accounting/entries/:id" element={<RequirePage page="accounting"><Later><EntryPage /></Later></RequirePage>} />
        <Route path="accounting/invoices" element={<RequirePage page="invoices"><Later><InvoicesListPage /></Later></RequirePage>} />
        <Route path="accounting/invoices/:id" element={<RequirePage page="invoices"><Later><InvoiceFormPage /></Later></RequirePage>} />
        <Route path="accounting/reports" element={<RequirePage page="accounting_reports"><Later><ReportsPage /></Later></RequirePage>} />
        <Route path="accounting/accounts" element={<RequirePage page="accounts"><Later><AccountsPage /></Later></RequirePage>} />

        <Route path="kassa" element={<RequirePage page="kassa"><Later><KassaPage /></Later></RequirePage>} />
        <Route path="kassa/orders" element={<RequirePage page="cash_orders"><Later><CashOrdersListPage /></Later></RequirePage>} />
        <Route path="kassa/orders/:id" element={<RequirePage page="cash_orders"><Later><CashOrderFormPage /></Later></RequirePage>} />
        <Route path="kassa/book" element={<RequirePage page="cash_book"><Later><CashBookPage /></Later></RequirePage>} />
        <Route path="kassa/payment-requests" element={<RequirePage page="payment_requests"><Later><PaymentRequestsListPage /></Later></RequirePage>} />
        <Route path="kassa/payment-requests/:id" element={<RequirePage page="payment_requests"><Later><PaymentRequestFormPage /></Later></RequirePage>} />

        <Route path="service" element={<RequirePage page={PAGE_REQUESTS}><Later><ServiceRequestsListPage /></Later></RequirePage>} />
        <Route path="service/masters" element={<RequirePage page={PAGE_MASTERS}><Later><ServiceMastersListPage /></Later></RequirePage>} />
        <Route path="service/masters/:id" element={<RequirePage page={PAGE_MASTERS}><Later><ServiceMasterFormPage /></Later></RequirePage>} />
        <Route path="service/:id" element={<RequirePage page={PAGE_REQUESTS}><Later><ServiceRequestFormPage /></Later></RequirePage>} />

        <Route path="employees" element={<RequirePage page="employees"><EmployeesListPage /></RequirePage>} />
        <Route path="employees/:id" element={<RequirePage page="employees"><EmployeeFormPage /></RequirePage>} />

        <Route path="settings/users" element={<RequirePage page="users"><UsersListPage /></RequirePage>} />
        <Route path="settings/users/:id" element={<RequirePage page="users"><UserFormPage /></RequirePage>} />
        <Route path="settings/roles" element={<RequirePage page="roles"><RolesListPage /></RequirePage>} />
        <Route path="settings/roles/:id" element={<RequirePage page="roles"><RoleFormPage /></RequirePage>} />

        <Route path="settings/references" element={<RequirePage page="references"><ReferencesPage /></RequirePage>} />
        <Route path="settings/pricing" element={<RequirePage page="pricing"><PriceListsPage /></RequirePage>} />
        <Route path="settings/pricing/:id" element={<RequirePage page="pricing"><PriceListFormPage /></RequirePage>} />
        <Route path="settings" element={<Later><SettingsHomePage /></Later>} />
        <Route path="guide" element={<Later><GuidePage /></Later>} />
        <Route path="settings/profile-systems" element={<RequirePage page="profile_systems"><Later><ProfileSystemsListPage /></Later></RequirePage>} />
        <Route path="settings/profile-systems/:id" element={<RequirePage page="profile_systems"><Later><ProfileSystemFormPage /></Later></RequirePage>} />
        <Route path="settings/workstations" element={<RequirePage page="shop_floor"><Later><WorkstationsListPage /></Later></RequirePage>} />
        <Route path="settings/workstations/:id" element={<RequirePage page="shop_floor"><Later><WorkstationFormPage /></Later></RequirePage>} />
        <Route path="settings/company" element={<RequirePage page="company"><CompanyPage /></RequirePage>} />
        <Route path="settings/approval-steps" element={<RequirePage page="approval_steps"><Later><ApprovalStepsPage /></Later></RequirePage>} />
        <Route path="system/claude" element={<RequirePage page="mcp"><Later><McpPage /></Later></RequirePage>} />
        <Route path="system/specs" element={<RequirePage page="specs"><Later><SpecsPage /></Later></RequirePage>} />
        <Route path="system/ideas" element={<RequirePage page="fix_ideas"><Later><IdeasListPage /></Later></RequirePage>} />
        <Route path="system/ideas/:id" element={<RequirePage page="fix_ideas"><Later><IdeaFormPage /></Later></RequirePage>} />

        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}

function NotFound() {
  return (
    <div className="grid min-h-[60vh] place-items-center text-center">
      <div>
        <h2 className="t-h2">Sahifa topilmadi</h2>
        <p className="mt-1 text-sm text-muted">Manzilni tekshiring yoki chap menyudan tanlang.</p>
      </div>
    </div>
  );
}
