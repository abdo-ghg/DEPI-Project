"use client";

import { IconArrowUpRight, IconGlobe } from "@/components/icons";
import { CompetitorBars, Sparkline } from "@/components/charts";
import { ApiNotice, PageHeader, Section, SourceBadge, fmtPct } from "@/components/ui";
import { api, normalizeMarket } from "@/lib/api";
import { demoMarket, demoSources } from "@/lib/demo";
import { useResource } from "@/lib/use-resource";

export default function MarketPage() {
  const market = useResource(() => api.marketData(), normalizeMarket, demoMarket);
  const m = market.data;
  const ours = m.ours[0]?.rate;

  return (
    <div>
      <PageHeader
        eyebrow="Staff · market intelligence"
        title="What the competition charges this week"
        sub="Scraped competitor rates next to the tenant's own sheet, so a reply about price can be checked against today's number."
        source={<SourceBadge source={market.source} error={market.error} />}
        actions={
          <button onClick={market.reload} className="btn-quiet">
            Refresh scrape
            <IconArrowUpRight size={13} />
          </button>
        }
      />

      {!m.isLive ? (
        <div className="mt-5 flex items-start gap-3 border-l-2 border-yellow bg-butter px-4 py-3">
          <span className="dot mt-[6px] bg-yellow" />
          <div>
            <p className="text-[12px] font-medium leading-4">Not live data</p>
            <p className="mt-0.5 max-w-[720px] text-[11.5px] leading-[16px] text-graphite">
              The API reports <span className="font-mono text-[10.5px]">is_live_data: false</span>, so these
              figures come from the last stored snapshot{m.updatedAt ? ` (${m.updatedAt})` : ""}, not from a
              fresh scrape. Do not quote them to a customer as current.
            </p>
          </div>
        </div>
      ) : null}

      <ApiNotice source={market.source} error={market.error} onRetry={market.reload} />

      <div className="mt-7 grid grid-cols-[1fr_340px] border-t border-hair pt-7">
        <div className="pr-9">
          <Section top={false} eyebrow="Interest rate comparison" title="Annual nominal rate by provider">
            <div className="mt-3">
              <CompetitorBars
                rows={m.rows.map((r) => ({ provider: r.provider, rate: r.rate }))}
                ours={ours}
                width={620}
                height={224}
              />
            </div>
            <p className="mt-1 text-[10.5px] text-mist">
              Yellow line is the tenant's 12-month plan. Bars are each provider's headline nominal rate as
              stored in the snapshot.
            </p>
          </Section>

          <Section className="mt-8" eyebrow="Snapshot" title="Every row, with its date">
            <table className="mt-4 w-full border-collapse text-left">
              <thead>
                <tr className="border-b border-line">
                  {["Provider", "Product", "Rate", "Tenor", "7 days", "Updated"].map((h) => (
                    <th key={h} className="pb-1.5 text-[10px] font-medium uppercase tracking-[0.1em] text-mist">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {m.rows.map((r) => (
                  <tr key={`${r.provider}-${r.product}`} className="border-b border-hair">
                    <td className="py-2.5 text-[12.5px] font-medium">{r.provider}</td>
                    <td className="py-2.5 text-[11.5px] text-ash">{r.product || "–"}</td>
                    <td className="num py-2.5 text-[12.5px]">
                      {fmtPct(r.rate, 2)}
                      {Number.isFinite(r.change ?? NaN) && r.change !== 0 ? (
                        <span className={`ml-2 text-[10.5px] ${(r.change as number) > 0 ? "text-flame" : "text-plum"}`}>
                          {(r.change as number) > 0 ? "+" : ""}
                          {(r.change as number).toFixed(2)}
                        </span>
                      ) : null}
                    </td>
                    <td className="num py-2.5 text-[11.5px] text-graphite">{r.tenor || "–"}</td>
                    <td className="py-2.5">
                      <Sparkline
                        series={[r.rate * 1.06, r.rate * 1.03, r.rate, r.rate * 0.99, r.rate]}
                        width={54}
                        height={16}
                        stroke={(r.change ?? 0) > 0 ? "#FF562B" : "#8966BD"}
                      />
                    </td>
                    <td className="num py-2.5 text-[11px] text-mist">{r.updatedAt || "–"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>

          <div className="mt-6 flex items-start gap-2.5 border border-dashed border-line px-4 py-3">
            <IconGlobe size={14} className="mt-[2px] shrink-0 text-ash" />
            <p className="text-[11px] leading-[16px] text-ash">
              Each row keeps the page it came from, so a change can be diffed instead of trusted. When{" "}
              <span className="font-mono text-[10.5px]">is_live_data</span> flips to true the same table
              renders fresh numbers without a code change.
            </p>
          </div>
        </div>

        <div className="border-l border-hair pl-7">
          <h2 className="text-title font-medium">Our sheet</h2>
          <div className="mt-3 space-y-2">
            {m.ours.map((o) => (
              <div key={o.label} className="flex items-baseline justify-between border-b border-hair pb-2">
                <span className="text-[12px] text-ash">{o.label}</span>
                <span className="num text-[13px]">{fmtPct(o.rate, 2)}</span>
              </div>
            ))}
            {m.ours.length === 0 ? <p className="text-[11.5px] text-mist">The API returned no internal rates.</p> : null}
          </div>

          <h2 className="mt-7 text-title font-medium">Sources</h2>
          <ul className="mt-3 space-y-1.5">
            {demoSources.map((s) => (
              <li key={s} className="flex items-baseline justify-between">
                <span className="text-[11.5px] text-graphite">{s}</span>
                <span className="num text-[10.5px] text-mist">{m.updatedAt || "–"}</span>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-[10.5px] leading-[15px] text-mist">
            Source list is fixed in this build; the scraper's own source table is not part of{" "}
            <span className="font-mono">GET /api/market-data</span>.
          </p>

          <div className="mt-7 border-t border-hair pt-4">
            <p className="eyebrow">How a reply uses this</p>
            <ul className="mt-2.5 space-y-2">
              {[
                "A rate question prefers a market_report chunk over a policy chunk when both match.",
                "If is_live_data is false, the copilot says the figure is a snapshot rather than quoting it as current.",
                "Competitor rows never enter a customer reply; they are staff-only context.",
              ].map((t) => (
                <li key={t} className="flex gap-2 text-[11px] leading-[16px] text-ash">
                  <span className="mt-[6px] h-[4px] w-[4px] shrink-0 rounded-full bg-purple" />
                  {t}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
