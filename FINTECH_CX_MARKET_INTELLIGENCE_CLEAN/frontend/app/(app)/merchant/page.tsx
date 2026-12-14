"use client";

import { useCallback, useEffect, useState } from "react";
import { IconCheck, IconPlus, IconShield, IconSpark } from "@/components/icons";
import { Empty, Field, PageHeader, Pill, Section, StatusPill, inputClass } from "@/components/ui";
import { API_BASE, api } from "@/lib/api";
import { getSession } from "@/lib/auth";
import { usePreferences } from "@/lib/preferences";
import type { MerchantOffer, MerchantProduct, MerchantProfile } from "@/lib/types";

type Tab = "catalog" | "offers";

export default function MerchantPortalPage() {
  const { lang } = usePreferences();
  const isAr = lang === "ar";
  const [tab, setTab] = useState<Tab>("catalog");

  const [profile, setProfile] = useState<MerchantProfile | null>(null);
  const [products, setProducts] = useState<MerchantProduct[]>([]);
  const [offers, setOffers] = useState<MerchantOffer[]>([]);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Add Product Form state
  const [sku, setSku] = useState("");
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("Smartphones");
  const [priceEgp, setPriceEgp] = useState("");
  const [stockQty, setStockQty] = useState("10");
  const [description, setDescription] = useState("");
  const [sellingPoints, setSellingPoints] = useState("");
  const [targetAudience, setTargetAudience] = useState("");
  const [savingProd, setSavingProd] = useState(false);

  // Bulk Upload Modal state
  const [bulkOpen, setBulkOpen] = useState(false);
  const [bulkFile, setBulkFile] = useState<File | null>(null);
  const [bulkBusy, setBulkBusy] = useState(false);
  const [bulkResult, setBulkResult] = useState<{
    imported_count: number;
    error_count: number;
    errors: { row: number; sku: string; errors: string[] }[];
  } | null>(null);

  // Create Offer Form state
  const [offerTitle, setOfferTitle] = useState("");
  const [offerProductId, setOfferProductId] = useState("");
  const [offerType, setOfferType] = useState<MerchantOffer["offer_type"]>("zero_interest_bnpl");
  const [discountValue, setDiscountValue] = useState("0.00");
  const [bnplMonths, setBnplMonths] = useState("12");
  const [promoCode, setPromoCode] = useState("");
  const [startsAt, setStartsAt] = useState(() => new Date().toISOString().slice(0, 16));
  const [endsAt, setEndsAt] = useState(() => new Date(Date.now() + 14 * 86400_000).toISOString().slice(0, 16));
  const [savingOffer, setSavingOffer] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [prof, prods, offs] = await Promise.all([
        api.merchantProfile() as Promise<MerchantProfile>,
        api.merchantProducts() as Promise<{ products: MerchantProduct[] }>,
        api.merchantOffers() as Promise<{ offers: MerchantOffer[] }>,
      ]);
      setProfile(prof);
      setProducts(prods.products ?? []);
      setOffers(offs.offers ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load merchant portal.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleAddProduct(e: React.FormEvent) {
    e.preventDefault();
    setSavingProd(true);
    setError(null);
    setNotice(null);
    try {
      await api.createMerchantProduct({
        sku,
        title,
        category,
        price_egp: priceEgp,
        stock_qty: Number(stockQty),
        description,
        key_selling_points: sellingPoints,
        target_audience: targetAudience,
      });
      setSku("");
      setTitle("");
      setPriceEgp("");
      setDescription("");
      setSellingPoints("");
      setTargetAudience("");
      setNotice(isAr ? "تم إضافة المنتج وفهرسته في المساعد الذكي بنجاح." : "Product created and indexed into Sales AI.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add product.");
    } finally {
      setSavingProd(false);
    }
  }

  async function handleBulkUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!bulkFile) return;
    setBulkBusy(true);
    setBulkResult(null);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", bulkFile);
      const res = (await api.bulkUploadProducts(fd)) as {
        imported_count: number;
        error_count: number;
        errors: { row: number; sku: string; errors: string[] }[];
      };
      setBulkResult(res);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bulk upload failed.");
    } finally {
      setBulkBusy(false);
    }
  }

  async function handleDownloadTemplate() {
    const session = getSession();
    const token =
      session?.token && session.token !== "demo-session"
        ? session.token
        : "token-merchant-001-ten-demo-01";
    const res = await fetch(`${API_BASE}/api/merchant/products/template`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "products_template.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function handleCreateOffer(e: React.FormEvent) {
    e.preventDefault();
    setSavingOffer(true);
    setError(null);
    setNotice(null);
    try {
      await api.createMerchantOffer({
        product_id: offerProductId || null,
        title: offerTitle,
        offer_type: offerType,
        discount_value: offerType === "zero_interest_bnpl" ? "0.00" : discountValue,
        bnpl_months: offerType === "zero_interest_bnpl" ? Number(bnplMonths) : null,
        promo_code: promoCode.trim() || null,
        starts_at: new Date(startsAt).toISOString(),
        ends_at: new Date(endsAt).toISOString(),
      });
      setOfferTitle("");
      setPromoCode("");
      setNotice(isAr ? "تم إنشاء العرض بنجاح." : "Offer created successfully.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create offer.");
    } finally {
      setSavingOffer(false);
    }
  }

  const offerBadgeTone = (s: MerchantOffer["status"]) =>
    s === "ACTIVE" ? "purple" : s === "SCHEDULED" ? "yellow" : "line";

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={isAr ? "بوابة التجار · إدارة الكتالوج والعروض" : "MERCHANT PORTAL · CATALOG & BNPL OFFERS"}
        title={profile ? profile.name : isAr ? "بوابة التاجر" : "Merchant Portal"}
        sub={
          isAr
            ? "أضف منتجاتك، ارفع الكتالوج دفعة واحدة عبر CSV/Excel، اربط Webhook المزامنة، وأنشئ عروض 0% تقسيط."
            : "Manage your product catalog, bulk-import CSV/Excel sheets, configure webhook sync, and launch 0% BNPL offers."
        }
        actions={
          <div className="inline-flex border border-line bg-cream">
            <button
              type="button"
              onClick={() => setTab("catalog")}
              className={`px-4 py-2 text-[12px] font-medium transition-colors ${
                tab === "catalog" ? "bg-ink text-cream" : "text-ash hover:text-ink"
              }`}
            >
              {isAr ? `المنتجات (${products.length})` : `Product Catalog (${products.length})`}
            </button>
            <button
              type="button"
              onClick={() => setTab("offers")}
              className={`px-4 py-2 text-[12px] font-medium transition-colors ${
                tab === "offers" ? "bg-ink text-cream" : "text-ash hover:text-ink"
              }`}
            >
              {isAr ? `العروض وخطط BNPL (${offers.length})` : `Offers & BNPL Plans (${offers.length})`}
            </button>
          </div>
        }
      />

      {notice ? (
        <div className="flex items-center gap-2 border-s-2 border-purple bg-lilac/50 px-4 py-2.5 text-[12px] text-ink">
          <IconCheck size={14} className="text-plum" />
          {notice}
        </div>
      ) : null}
      {error ? (
        <div className="border-s-2 border-flame bg-[#FFE7DF] px-4 py-2.5 text-[12px] text-graphite">{error}</div>
      ) : null}

      {tab === "catalog" ? (
        <>
          {/* Product Catalog Table */}
          <Section
            eyebrow={isAr ? "المنتجات المسجلة" : "CATALOG INVENTORY"}
            title={isAr ? "جدول المنتجات" : "Product Catalog"}
            aside={
              <button type="button" onClick={() => setBulkOpen(true)} className="btn-quiet py-1.5">
                <IconPlus size={13} />
                {isAr ? "رفع جماعي (CSV / Excel)" : "Bulk Upload"}
              </button>
            }
          >
            {loading ? (
              <p className="mt-4 text-[12px] text-mist">{isAr ? "جاري التحميل…" : "Loading…"}</p>
            ) : products.length === 0 ? (
              <div className="mt-4">
                <Empty
                  title={isAr ? "لا توجد منتجات بعد" : "No products yet"}
                  body={isAr ? "أضف منتجك الأول من النموذج بالأسفل." : "Add your first product below."}
                />
              </div>
            ) : (
              <div className="mt-4 overflow-x-auto border border-line">
                <table className="w-full text-start text-[12.5px]">
                  <thead className="border-b border-line bg-sand/70 text-[11px] uppercase tracking-[0.06em] text-mist">
                    <tr>
                      <th className="px-4 py-2.5 text-start">SKU</th>
                      <th className="px-4 py-2.5 text-start">{isAr ? "المنتج" : "Product"}</th>
                      <th className="px-4 py-2.5 text-start">{isAr ? "الفئة" : "Category"}</th>
                      <th className="px-4 py-2.5 text-start">{isAr ? "السعر" : "Price"}</th>
                      <th className="px-4 py-2.5 text-start">{isAr ? "المخزون" : "Stock"}</th>
                      <th className="px-4 py-2.5 text-start">{isAr ? "الحالة" : "Status"}</th>
                      <th className="px-4 py-2.5 text-end">{isAr ? "إجراء" : "Action"}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-hair">
                    {products.map((p) => (
                      <tr key={p.product_id} className="hover:bg-sand/30">
                        <td className="px-4 py-3 font-mono text-[11px] text-graphite">{p.sku}</td>
                        <td className="px-4 py-3">
                          <p className="font-medium text-ink">{p.title}</p>
                          {p.key_selling_points ? (
                            <p className="mt-0.5 text-[11px] text-mist">{p.key_selling_points}</p>
                          ) : null}
                        </td>
                        <td className="px-4 py-3 text-graphite">{p.category}</td>
                        <td className="num px-4 py-3 font-medium">{p.price_egp} EGP</td>
                        <td className="num px-4 py-3">{p.stock_qty}</td>
                        <td className="px-4 py-3">
                          <StatusPill status={p.stock_qty > 0 ? "ACTIVE" : "OUT_OF_STOCK"} />
                        </td>
                        <td className="px-4 py-3 text-end">
                          <button
                            type="button"
                            onClick={async () => {
                              await api.deleteMerchantProduct(p.product_id);
                              await loadAll();
                            }}
                            className="text-[11px] text-flame underline"
                          >
                            {isAr ? "حذف" : "Delete"}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Section>

          {/* Add Product Form + Webhook Sync Panel */}
          <div className="grid gap-8 lg:grid-cols-[1.5fr_1fr]">
            <Section
              eyebrow={isAr ? "إضافة منتج جديد" : "ADD PRODUCT"}
              title={isAr ? "تفاصيل المنتج وبيانات الذكاء الاصطناعي" : "Product details & AI metadata"}
            >
              <form onSubmit={handleAddProduct} className="mt-4 grid gap-4 sm:grid-cols-2">
                <Field label="SKU">
                  <input required value={sku} onChange={(e) => setSku(e.target.value)} placeholder="SAM-A56-256" className={inputClass} />
                </Field>
                <Field label={isAr ? "الفئة" : "Category"}>
                  <input required value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Smartphones" className={inputClass} />
                </Field>
                <Field label={isAr ? "اسم المنتج" : "Product Title"} className="sm:col-span-2">
                  <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Samsung Galaxy A56 5G" className={inputClass} />
                </Field>
                <Field label={isAr ? "السعر (جنيه مصري)" : "Price (EGP)"}>
                  <input required type="number" step="0.01" value={priceEgp} onChange={(e) => setPriceEgp(e.target.value)} placeholder="14500.00" className={inputClass} />
                </Field>
                <Field label={isAr ? "الكمية المتوفرة" : "Stock Quantity"}>
                  <input required type="number" min="0" value={stockQty} onChange={(e) => setStockQty(e.target.value)} className={inputClass} />
                </Field>
                <Field label={isAr ? "الوصف" : "Description"} className="sm:col-span-2">
                  <textarea rows={2} value={description} onChange={(e) => setDescription(e.target.value)} className={inputClass} />
                </Field>
                <Field
                  label={isAr ? "نقاط البيع الرئيسية (اختياري للذكاء الاصطناعي)" : "Key Selling Points (Optional · AI)"}
                  className="sm:col-span-2"
                >
                  <input
                    value={sellingPoints}
                    onChange={(e) => setSellingPoints(e.target.value)}
                    placeholder={isAr ? "شاشة 120Hz، بطارية يومين، ضمان محلي" : "120Hz AMOLED, 2-day battery, local warranty"}
                    className={inputClass}
                  />
                </Field>
                <Field
                  label={isAr ? "الجمهور المستهدف (اختياري للذكاء الاصطناعي)" : "Target Audience (Optional · AI)"}
                  className="sm:col-span-2"
                >
                  <input
                    value={targetAudience}
                    onChange={(e) => setTargetAudience(e.target.value)}
                    placeholder={isAr ? "الطلاب وصناع المحتوى" : "Students, professionals, mobile photographers"}
                    className={inputClass}
                  />
                </Field>
                <div className="sm:col-span-2">
                  <button type="submit" disabled={savingProd} className="btn-ink">
                    <IconPlus size={13} />
                    {savingProd ? (isAr ? "جاري الحفظ…" : "Saving…") : isAr ? "إضافة المنتج" : "Add Product"}
                  </button>
                </div>
              </form>
            </Section>

            <Section
              eyebrow={isAr ? "المزامنة التلقائية" : "API / WEBHOOK SYNC"}
              title={isAr ? "إعدادات Webhook الكتالوج" : "Webhook Sync Settings"}
            >
              <div className="mt-4 space-y-4 border border-line bg-beige/60 p-5">
                <div className="flex items-center gap-2 text-[12px] font-medium text-ink">
                  <IconShield size={15} className="text-purple" />
                  {isAr ? "توقيع HMAC-SHA256 مؤمّن" : "HMAC-SHA256 Signed Sync"}
                </div>
                <div>
                  <p className="text-[10.5px] uppercase tracking-[0.08em] text-mist">Webhook URL</p>
                  <code className="mt-1 block break-all border border-line bg-cream px-3 py-2 font-mono text-[11px]">
                    {API_BASE}
                    {profile?.webhook_url ?? "/api/merchant/webhook/sync"}
                  </code>
                </div>
                <div>
                  <p className="text-[10.5px] uppercase tracking-[0.08em] text-mist">Webhook Secret</p>
                  <code className="mt-1 block break-all border border-line bg-cream px-3 py-2 font-mono text-[11px]">
                    {profile?.webhook_secret ?? "whsec_..."}
                  </code>
                </div>
                <div>
                  <p className="text-[10.5px] uppercase tracking-[0.08em] text-mist">Headers</p>
                  <p className="mt-1 font-mono text-[11px] text-graphite">
                    X-Merchant-Id: {profile?.merchant_id ?? "MER-TECH-01"}
                    <br />
                    X-Webhook-Signature: &lt;hmac_sha256_hex&gt;
                  </p>
                </div>
              </div>
            </Section>
          </div>
        </>
      ) : (
        /* Offers & BNPL Plans Tab */
        <div className="grid gap-8 lg:grid-cols-[1.2fr_1.4fr]">
          <Section
            eyebrow={isAr ? "إنشاء عرض جديد" : "LAUNCH OFFER"}
            title={isAr ? "عروض الخصم وخطط 0% تقسيط" : "Create Discount or 0% BNPL Offer"}
          >
            <form onSubmit={handleCreateOffer} className="mt-4 space-y-4">
              <Field label={isAr ? "عنوان العرض" : "Offer Title"}>
                <input
                  required
                  value={offerTitle}
                  onChange={(e) => setOfferTitle(e.target.value)}
                  placeholder={isAr ? "تقسيط 0% فوائد لمدة 12 شهر" : "0% Interest for 12 Months"}
                  className={inputClass}
                />
              </Field>
              <Field label={isAr ? "المنتج المستهدف (اتركه فارغًا لكل منتجاتك)" : "Target Product (Blank = Store-wide)"}>
                <select value={offerProductId} onChange={(e) => setOfferProductId(e.target.value)} className={inputClass}>
                  <option value="">{isAr ? "كل منتجات المتجر" : "All Merchant Products"}</option>
                  {products.map((p) => (
                    <option key={p.product_id} value={p.product_id}>
                      {p.title} ({p.price_egp} EGP)
                    </option>
                  ))}
                </select>
              </Field>
              <div className="grid gap-3 sm:grid-cols-2">
                <Field label={isAr ? "نوع العرض" : "Offer Type"}>
                  <select
                    value={offerType}
                    onChange={(e) => setOfferType(e.target.value as MerchantOffer["offer_type"])}
                    className={inputClass}
                  >
                    <option value="zero_interest_bnpl">{isAr ? "تقسيط 0% فوائد" : "0% Interest BNPL"}</option>
                    <option value="percentage_discount">{isAr ? "خصم نسبة مئوية (%)" : "Percentage Discount (%)"}</option>
                    <option value="fixed_discount">{isAr ? "خصم مبلغ ثابت (EGP)" : "Fixed Discount (EGP)"}</option>
                    <option value="promo_code">{isAr ? "كود خصم (Promo Code)" : "Promo Code (%)"}</option>
                  </select>
                </Field>
                {offerType === "zero_interest_bnpl" ? (
                  <Field label={isAr ? "عدد الشهور" : "BNPL Months"}>
                    <select value={bnplMonths} onChange={(e) => setBnplMonths(e.target.value)} className={inputClass}>
                      <option value="6">6 {isAr ? "شهور" : "months"}</option>
                      <option value="12">12 {isAr ? "شهر" : "months"}</option>
                      <option value="18">18 {isAr ? "شهر" : "months"}</option>
                      <option value="24">24 {isAr ? "شهر" : "months"}</option>
                    </select>
                  </Field>
                ) : (
                  <Field label={offerType === "fixed_discount" ? (isAr ? "قيمة الخصم (EGP)" : "Discount (EGP)") : (isAr ? "نسبة الخصم (%)" : "Discount (%)")}>
                    <input
                      required
                      type="number"
                      step="0.01"
                      value={discountValue}
                      onChange={(e) => setDiscountValue(e.target.value)}
                      className={inputClass}
                    />
                  </Field>
                )}
              </div>
              {offerType === "promo_code" ? (
                <Field label={isAr ? "كود الخصم" : "Promo Code"}>
                  <input value={promoCode} onChange={(e) => setPromoCode(e.target.value)} placeholder="SAVE15" className={inputClass} />
                </Field>
              ) : null}
              <div className="grid gap-3 sm:grid-cols-2">
                <Field label={isAr ? "تاريخ البداية" : "Starts At"}>
                  <input required type="datetime-local" value={startsAt} onChange={(e) => setStartsAt(e.target.value)} className={inputClass} />
                </Field>
                <Field label={isAr ? "تاريخ الانتهاء" : "Ends At"}>
                  <input required type="datetime-local" value={endsAt} onChange={(e) => setEndsAt(e.target.value)} className={inputClass} />
                </Field>
              </div>
              <button type="submit" disabled={savingOffer} className="btn-ink">
                <IconSpark size={13} />
                {savingOffer ? (isAr ? "جاري الإنشاء…" : "Creating…") : isAr ? "إطلاق العرض" : "Launch Offer"}
              </button>
            </form>
          </Section>

          <Section
            eyebrow={isAr ? "العروض المسجلة" : "LIVE OFFERS"}
            title={isAr ? "حالة العروض (مجدول · نشط · منتهي)" : "Offers Status (Scheduled · Active · Expired)"}
          >
            <div className="mt-4 space-y-3">
              {offers.length === 0 ? (
                <Empty
                  title={isAr ? "لا توجد عروض بعد" : "No offers yet"}
                  body={isAr ? "أنشئ عرضًا جديدًا ليظهر في المتجر والمساعد الذكي." : "Create an offer to surface it in the Marketplace and Sales AI."}
                />
              ) : (
                offers.map((o) => (
                  <div key={o.offer_id} className="flex items-start justify-between gap-4 border border-line bg-cream p-4">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <Pill tone={offerBadgeTone(o.status)}>
                          {o.status === "ACTIVE"
                            ? isAr ? "نشط" : "Active"
                            : o.status === "SCHEDULED"
                              ? isAr ? "مجدول" : "Scheduled"
                              : isAr ? "منتهي" : "Expired"}
                        </Pill>
                        <span className="font-mono text-[10.5px] text-mist">{o.offer_id}</span>
                        {o.promo_code ? <Pill tone="quiet">{o.promo_code}</Pill> : null}
                      </div>
                      <p className="mt-2 text-[13.5px] font-medium text-ink">{o.title}</p>
                      <p className="mt-1 text-[11.5px] text-ash">
                        {o.offer_type === "zero_interest_bnpl"
                          ? `0% BNPL · ${o.bnpl_months ?? 12}m`
                          : o.offer_type === "fixed_discount"
                            ? `-${o.discount_value} EGP`
                            : `-${o.discount_value}%`}
                        {" · "}
                        {o.starts_at.slice(0, 10)} → {o.ends_at.slice(0, 10)}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={async () => {
                        await api.deleteMerchantOffer(o.offer_id);
                        await loadAll();
                      }}
                      className="text-[11px] text-flame underline"
                    >
                      {isAr ? "حذف" : "Delete"}
                    </button>
                  </div>
                ))
              )}
            </div>
          </Section>
        </div>
      )}

      {/* Bulk Upload Modal */}
      {bulkOpen ? (
        <div className="fixed inset-0 z-50 grid place-items-center bg-ink/45 p-4">
          <div className="w-full max-w-[540px] border border-line bg-cream p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-[16px] font-semibold">
                {isAr ? "رفع جماعي للمنتجات (CSV / Excel)" : "Bulk Upload Products (CSV / Excel)"}
              </h3>
              <button type="button" onClick={() => setBulkOpen(false)} className="text-mist hover:text-ink">
                ✕
              </button>
            </div>
            <p className="mt-1.5 text-[12px] text-ash">
              {isAr
                ? "حمّل قالب CSV الرسمي، أضف منتجاتك، ثم ارفع الملف مع عرض تفصيلي لأي أخطاء على مستوى الصفوف."
                : "Download the CSV template, fill in your products, and upload with row-level validation feedback."}
            </p>
            <div className="mt-4">
              <button type="button" onClick={handleDownloadTemplate} className="btn-quiet py-1.5 text-[12px]">
                {isAr ? "تحميل قالب CSV" : "Download CSV Template"}
              </button>
            </div>
            <form onSubmit={handleBulkUpload} className="mt-4 space-y-4">
              <input
                type="file"
                accept=".csv,.xlsx,.xls"
                onChange={(e) => setBulkFile(e.target.files?.[0] ?? null)}
                className={inputClass}
              />
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setBulkOpen(false)} className="btn-quiet">
                  {isAr ? "إلغاء" : "Cancel"}
                </button>
                <button type="submit" disabled={!bulkFile || bulkBusy} className="btn-ink disabled:opacity-60">
                  {bulkBusy ? (isAr ? "جاري الرفع…" : "Uploading…") : isAr ? "رفع وفهرسة" : "Upload & Index"}
                </button>
              </div>
            </form>
            {bulkResult ? (
              <div className="mt-4 border-t border-hair pt-3 text-[12px]">
                <p className="font-medium text-ink">
                  {isAr
                    ? `تم استيراد ${bulkResult.imported_count} منتج · أخطاء: ${bulkResult.error_count}`
                    : `Imported ${bulkResult.imported_count} products · Errors: ${bulkResult.error_count}`}
                </p>
                {bulkResult.errors.length > 0 ? (
                  <ul className="mt-2 max-h-[150px] space-y-1 overflow-y-auto border border-flame/30 bg-[#FFE7DF] p-2.5 text-[11px] text-graphite">
                    {bulkResult.errors.map((e, i) => (
                      <li key={i}>
                        Row {e.row} ({e.sku || "no SKU"}): {e.errors.join(", ")}
                      </li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  );
}
