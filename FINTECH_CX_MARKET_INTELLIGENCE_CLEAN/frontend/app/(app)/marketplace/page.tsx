"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { IconArrowUpRight, IconCheck, IconSpark, IconWallet } from "@/components/icons";
import { Empty, PageHeader, Pill, Section, Stat, inputClass } from "@/components/ui";
import { api } from "@/lib/api";
import { usePreferences } from "@/lib/preferences";
import type { MarketplaceFeed } from "@/lib/types";

function MarketplaceInner() {
  const { lang } = usePreferences();
  const isAr = lang === "ar";
  const searchParams = useSearchParams();
  const checkoutToken = searchParams.get("checkout");

  const [feed, setFeed] = useState<MarketplaceFeed | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [q, setQ] = useState("");
  const [category, setCategory] = useState("all");
  const [merchantId, setMerchantId] = useState("all");
  const [withinLimit, setWithinLimit] = useState(true);
  const [sort, setSort] = useState("lowest_monthly");
  const [dealIdx, setDealIdx] = useState(0);
  const [reservationInfo, setReservationInfo] = useState<Record<string, unknown> | null>(null);

  const loadFeed = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const raw = (await api.marketplaceFeed({
        q: q.trim() || undefined,
        category,
        merchant_id: merchantId,
        within_limit: withinLimit,
        sort,
      })) as MarketplaceFeed;
      setFeed(raw);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load marketplace.");
    } finally {
      setLoading(false);
    }
  }, [q, category, merchantId, withinLimit, sort]);

  useEffect(() => {
    void loadFeed();
  }, [loadFeed]);

  useEffect(() => {
    if (!checkoutToken) {
      setReservationInfo(null);
      return;
    }
    api
      .checkoutReservation(checkoutToken)
      .then((res) => setReservationInfo(res as Record<string, unknown>))
      .catch(() => setReservationInfo(null));
  }, [checkoutToken]);

  const hotDeals = feed?.hot_deals ?? [];
  const activeDeal = hotDeals.length ? hotDeals[dealIdx % hotDeals.length] : null;

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={isAr ? "المتجر الذكي · التقسيط المرن" : "SMART MARKETPLACE · BNPL"}
        title={isAr ? "تسوق بالتقسيط ضمن حدك الائتماني" : "Shop with installments within your limit"}
        sub={
          isAr
            ? "اكتشف العروض النشطة وخطط 0% فوائد المحسوبة بدقة وفق رصيدك المتاح، أو اسأل المساعد الذكي فورًا."
            : "Browse active 0% BNPL deals and products pre-qualified against your server-verified available credit limit."
        }
        actions={
          <Link href="/chat" className="btn-ink">
            <IconSpark size={13} />
            {isAr ? "اسأل مستشار المبيعات الذكي" : "Ask Sales AI"}
          </Link>
        }
      />

      {reservationInfo ? (
        <div className="flex flex-wrap items-center justify-between gap-4 border-s-4 border-purple bg-lilac/60 px-5 py-4">
          <div className="flex items-start gap-3">
            <IconCheck size={18} className="mt-0.5 text-plum" />
            <div>
              <p className="text-[13px] font-semibold text-ink">
                {isAr ? "تم حجز طلب التقسيط بنجاح!" : "Installment reservation confirmed!"}
              </p>
              <p className="mt-0.5 text-[12px] text-graphite">
                {String(reservationInfo.product_title ?? "")} —{" "}
                <strong className="num">{String(reservationInfo.monthly_installment_egp ?? "")} EGP/mo</strong> (
                {String(reservationInfo.months ?? "")} {isAr ? "شهر" : "months"}) ·{" "}
                <span className="font-mono text-[11px]">{String(reservationInfo.reservation_id ?? "")}</span>
              </p>
            </div>
          </div>
          <Link href="/marketplace" className="btn-quiet py-1.5 text-[11.5px]">
            {isAr ? "إغلاق" : "Dismiss"}
          </Link>
        </div>
      ) : null}

      {/* Credit Limit Summary Bar */}
      <div className="grid grid-cols-3 gap-6 border border-line bg-beige/60 px-6 py-5">
        <Stat
          label={isAr ? "الحد الائتماني المتاح لك الآن" : "Available credit limit"}
          value={feed ? `${Number(feed.available_credit_limit_egp).toLocaleString("en-US")} EGP` : "–"}
          delta={isAr ? "مُتحقق منه تلقائيًا من الخادم" : "Server-verified buying power"}
          tone="purple"
        />
        <Stat
          label={isAr ? "المنتجات المتاحة لك" : "Eligible products"}
          value={feed ? String(feed.products.length) : "–"}
          delta={withinLimit ? (isAr ? "ضمن حدك الائتماني فقط" : "Within your credit limit") : (isAr ? "كل المنتجات المتوفرة" : "All in-stock items")}
        />
        <Stat
          label={isAr ? "العروض النشطة حاليًا" : "Active hot deals"}
          value={String(hotDeals.length)}
          delta={isAr ? "عروض 0% فوائد وخصومات فورية" : "0% BNPL & instant discounts"}
        />
      </div>

      {/* Hot Deals Carousel Banner */}
      {activeDeal ? (
        <Section
          eyebrow={isAr ? "عروض محدودة المدة" : "LIMITED-TIME HOT DEALS"}
          title={isAr ? "أقوى عروض 0% فوائد والخصومات النشطة" : "Featured 0% BNPL & Expiring Offers"}
          aside={
            hotDeals.length > 1 ? (
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setDealIdx((i) => (i - 1 + hotDeals.length) % hotDeals.length)}
                  className="btn-quiet px-2.5 py-1 text-[11px]"
                >
                  {isAr ? "السابق" : "Prev"}
                </button>
                <span className="num px-2 text-[11px] text-mist">
                  {(dealIdx % hotDeals.length) + 1} / {hotDeals.length}
                </span>
                <button
                  type="button"
                  onClick={() => setDealIdx((i) => (i + 1) % hotDeals.length)}
                  className="btn-quiet px-2.5 py-1 text-[11px]"
                >
                  {isAr ? "التالي" : "Next"}
                </button>
              </div>
            ) : null
          }
        >
          <div className="mt-4 grid items-center gap-6 border border-line bg-yellow/85 p-6 text-ink md:grid-cols-[1.4fr_1fr]">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <Pill tone="ink">
                  {activeDeal.offer_type === "zero_interest_bnpl"
                    ? isAr ? "0% فوائد" : "0% BNPL"
                    : isAr ? "خصم نشط" : "HOT DEAL"}
                </Pill>
                <span className="text-[11px] font-medium text-ink/80">
                  {isAr ? "ينتهي في" : "Ends"}: {activeDeal.ends_at.slice(0, 10)}
                </span>
              </div>
              <h3 className="mt-3 text-[22px] font-semibold leading-7">{activeDeal.product_title}</h3>
              <p className="mt-1 text-[13px] text-ink/80">
                {activeDeal.offer_title} · {activeDeal.merchant_name}
              </p>
              <div className="mt-4 flex flex-wrap items-baseline gap-4">
                <span className="num text-[26px] font-bold">
                  {activeDeal.monthly_installment_egp} {isAr ? "ج.م/شهر" : "EGP/mo"}
                </span>
                <span className="text-[12.5px] font-medium text-ink/80">
                  {isAr ? activeDeal.plan_label_ar : activeDeal.plan_label}
                </span>
                <span className="num text-[12px] text-ink/70">
                  ({isAr ? "الإجمالي" : "Total"} {activeDeal.effective_price_egp} EGP)
                </span>
              </div>
              <div className="mt-5 flex flex-wrap gap-2.5">
                <Link
                  href={`/chat?product_id=${encodeURIComponent(activeDeal.product_id)}`}
                  className="btn-ink"
                >
                  {isAr ? "اسأل المساعد الذكي / احسب قسطك" : "Ask AI / Calculate Installment"}
                  <IconArrowUpRight size={13} />
                </Link>
              </div>
            </div>
            <div className="overflow-hidden border border-ink/15 bg-cream">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={activeDeal.image_url}
                alt={activeDeal.product_title}
                className="h-[200px] w-full object-cover"
              />
            </div>
          </div>
        </Section>
      ) : null}

      {/* Search, Filters & Credit-Limit Aware Feed */}
      <Section
        eyebrow={isAr ? "كتالوج المنتجات" : "CATALOG FEED"}
        title={isAr ? "تصفح المنتجات واحسب قسطك الشهري" : "Browse products by monthly installment"}
        aside={
          <label className="flex cursor-pointer items-center gap-2 border border-line bg-sand px-3 py-1.5 text-[12px] font-medium">
            <input
              type="checkbox"
              checked={withinLimit}
              onChange={(e) => setWithinLimit(e.target.checked)}
              className="accent-purple"
            />
            <IconWallet size={13} className="text-purple" />
            <span>{isAr ? "ضمن حدي الائتماني فقط" : "Within my credit limit only"}</span>
          </label>
        }
      >
        <div className="mt-4 grid gap-3 md:grid-cols-4">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder={isAr ? "ابحث عن موبايل، لابتوب، سامسونج…" : "Search Samsung, laptop, TV…"}
            className={inputClass}
          />
          <select value={category} onChange={(e) => setCategory(e.target.value)} className={inputClass}>
            <option value="all">{isAr ? "كل الفئات" : "All categories"}</option>
            {(feed?.categories ?? []).map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <select value={merchantId} onChange={(e) => setMerchantId(e.target.value)} className={inputClass}>
            <option value="all">{isAr ? "كل التجار" : "All merchants"}</option>
            {(feed?.merchants ?? []).map((m) => (
              <option key={m.merchant_id} value={m.merchant_id}>
                {m.name}
              </option>
            ))}
          </select>
          <select value={sort} onChange={(e) => setSort(e.target.value)} className={inputClass}>
            <option value="lowest_monthly">{isAr ? "الأقل قسطًا شهريًا" : "Lowest monthly installment"}</option>
            <option value="price_asc">{isAr ? "السعر: من الأقل للأعلى" : "Price: Low to High"}</option>
            <option value="price_desc">{isAr ? "السعر: من الأعلى للأقل" : "Price: High to Low"}</option>
          </select>
        </div>

        {error ? (
          <p className="mt-4 border-s-2 border-flame bg-[#FFE7DF] px-4 py-2.5 text-[12px] text-graphite">{error}</p>
        ) : null}

        {loading ? (
          <div className="mt-6 grid gap-4 md:grid-cols-3">
            {[1, 2, 3].map((n) => (
              <div key={n} className="h-[320px] animate-pulse border border-line bg-sand/50" />
            ))}
          </div>
        ) : (feed?.products ?? []).length === 0 ? (
          <div className="mt-6">
            <Empty
              title={isAr ? "لا توجد منتجات مطابقة" : "No matching products"}
              body={
                isAr
                  ? "جرب توسيع الفلتر أو إلغاء تحديد «ضمن حدي الائتماني» لعرض كل المنتجات."
                  : "Try clearing filters or unchecking 'Within my credit limit' to see the full catalog."
              }
            />
          </div>
        ) : (
          <div className="mt-6 grid gap-5 md:grid-cols-3">
            {(feed?.products ?? []).map((p) => (
              <article
                key={p.product_id}
                className="flex flex-col overflow-hidden border border-line bg-cream transition-colors hover:border-ink/40"
              >
                <div className="relative h-[168px] w-full bg-sand">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={p.image_url} alt={p.title} className="h-full w-full object-cover" />
                  <div className="absolute start-2.5 top-2.5 flex flex-wrap gap-1.5">
                    {p.is_zero_interest ? (
                      <Pill tone="yellow">{isAr ? "0% فوائد" : "0% BNPL"}</Pill>
                    ) : p.active_offer ? (
                      <Pill tone="purple">{isAr ? "عرض نشط" : "Active Offer"}</Pill>
                    ) : null}
                    {!p.affordable ? (
                      <Pill tone="flame">{isAr ? "أعلى من الحد" : "Above limit"}</Pill>
                    ) : null}
                  </div>
                </div>

                <div className="flex flex-1 flex-col p-4">
                  <div className="flex items-center justify-between gap-2 text-[10.5px] text-mist">
                    <span>{p.category}</span>
                    <span>{p.merchant_name}</span>
                  </div>
                  <h3 className="mt-1.5 text-[15px] font-medium leading-5 text-ink">{p.title}</h3>
                  {p.key_selling_points ? (
                    <p className="mt-1.5 line-clamp-2 text-[11.5px] leading-[17px] text-ash">{p.key_selling_points}</p>
                  ) : null}

                  {/* Prominent Monthly Installment + Secondary Total Price */}
                  <div className="mt-4 border-t border-hair pt-3">
                    <p className="text-[10.5px] uppercase tracking-[0.08em] text-mist">
                      {isAr ? "القسط الشهري يبدأ من" : "Starting monthly installment"}
                    </p>
                    <div className="mt-1 flex items-baseline justify-between gap-2">
                      <span className="num text-[22px] font-semibold text-plum">
                        {p.lead_monthly_egp} <span className="text-[12px] font-normal">{isAr ? "ج.م/شهر" : "EGP/mo"}</span>
                      </span>
                      <span className="num text-[11.5px] text-mist">
                        {isAr ? "الإجمالي" : "Total"}: {p.effective_price_egp} EGP
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-graphite">
                      {isAr ? p.lead_plan_label_ar : p.lead_plan_label}
                    </p>
                  </div>

                  <div className="mt-auto pt-4">
                    <Link
                      href={`/chat?product_id=${encodeURIComponent(p.product_id)}`}
                      className="btn-ink w-full justify-center py-2 text-[12px]"
                    >
                      <IconSpark size={13} />
                      {isAr ? "اسأل المساعد الذكي / احسب قسطك" : "Ask AI / Calculate Installment"}
                    </Link>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </Section>
    </div>
  );
}

export default function MarketplacePage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-mist">Loading marketplace…</div>}>
      <MarketplaceInner />
    </Suspense>
  );
}
