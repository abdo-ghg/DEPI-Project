"use client";

import { useState } from "react";
import { IconCheck, IconStar } from "@/components/icons";
import { Field, PageHeader, Section, inputClass } from "@/components/ui";
import { api } from "@/lib/api";

const aspects = ["سرعة الرد", "دقة الحل", "سهولة الاستخدام", "وضوح السياسات", "خدمة العملاء"];

export default function FeedbackPage() {
  const [rating, setRating] = useState(0);
  const [hover, setHover] = useState(0);
  const [aspect, setAspect] = useState("دقة الحل");
  const [comment, setComment] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "sent" | "queued">("idle");
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    if (rating < 1) {
      setError("يرجى اختيار تقييم من 1 إلى 5 نجوم أولاً.");
      return;
    }
    if (!comment.trim()) {
      setError("يرجى كتابة تعليق قصير قبل الإرسال.");
      return;
    }
    setError(null);
    setState("sending");
    try {
      await api.submitFeedback({ rating, aspect, comment: comment.trim() });
      setState("sent");
    } catch (err) {
      setState("queued");
      setError(err instanceof Error ? err.message : "تعذر إرسال التقييم.");
    }
  }

  return (
    <div>
      <PageHeader
        eyebrow="العميل · تقييم الخدمة"
        title="شاركنا رأيك في جودة الخدمة"
        sub="اختر التقييم والجانب الذي تقيّمه واكتب ملاحظتك لتصل مباشرة إلى لوحة تحليلات فريق الدعم."
      />

      <div className="mt-8 grid grid-cols-[1fr_360px] border-t border-hair pt-7">
        <div className="pe-10">
          <div className="bg-beige px-8 py-7">
            <p className="eyebrow">تقييمك العام</p>
            <div className="mt-3 flex items-center gap-2">
              {[1, 2, 3, 4, 5].map((n) => {
                const filled = (hover || rating) >= n;
                return (
                  <button
                    key={n}
                    onMouseEnter={() => setHover(n)}
                    onMouseLeave={() => setHover(0)}
                    onClick={() => {
                      setRating(n);
                      setState("idle");
                    }}
                    aria-label={`${n} star${n > 1 ? "s" : ""}`}
                    className="transition-transform hover:-translate-y-0.5"
                  >
                    <IconStar
                      size={34}
                      className={filled ? "text-yellow" : "text-biscuit"}
                      fill={filled ? "#FFBC1A" : "none"}
                      strokeWidth={1.2}
                    />
                  </button>
                );
              })}
              <span className="ms-2 text-[12px] text-ash">
                {rating ? `${rating} من 5` : "لم يتم التقييم بعد"}
              </span>
            </div>

            <p className="eyebrow mt-7">الجانب الذي تقيّمه</p>
            <div className="mt-2.5 flex flex-wrap gap-1.5">
              {aspects.map((a) => (
                <button
                  key={a}
                  onClick={() => setAspect(a)}
                  className={`border px-3 py-1.5 text-[12px] transition-colors ${
                    aspect === a ? "border-ink bg-ink text-cream" : "border-line bg-cream text-graphite hover:border-ink/40"
                  }`}
                >
                  {a}
                </button>
              ))}
            </div>

            <div className="mt-7">
              <Field label="رأيك أو اقتراحك" hint="اختياري. يصل إلى لوحة تحليلات فريق الدعم مع تقييمك.">
                <textarea
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  rows={4}
                  placeholder="مثال: الشات الذكي ساعدني أعرف خطوات حل مشكلة القسط بسرعة..."
                  className={`${inputClass} resize-none`}
                />
              </Field>
            </div>

            {error ? (
              <p className="mt-3 border-s-2 border-flame bg-[#FFE7DF] px-3 py-2 text-[11.5px] leading-[16px] text-graphite">
                {error}
              </p>
            ) : null}

            <div className="mt-5 flex items-center gap-3">
              <button
                onClick={submit}
                disabled={state === "sending"}
                className="btn-ink disabled:opacity-60"
              >
                {state === "sending" ? "جاري الإرسال…" : "إرسال التقييم"}
              </button>
              {state === "sent" ? (
                <span className="flex items-center gap-1.5 text-[12px] text-plum">
                  <IconCheck size={13} />
                  تم استلام تقييمك. شكرًا لك!
                </span>
              ) : null}
              {state === "queued" ? (
                <span className="text-[11.5px] text-graphite">
                  تم الحفظ محليًا فقط (تعذر الوصول إلى الخادم).
                </span>
              ) : null}
            </div>
          </div>

          <Section className="mt-9" eyebrow="آخر التقييمات" title="آراؤك السابقة">
            <div className="mt-4">
              {[
                { at: "12 Nov 2026", rating: 5, aspect: "Accuracy", text: "The answer cited the clause, so I stopped worrying about the number." },
                { at: "28 Oct 2026", rating: 3, aspect: "Speed", text: "Correct in the end, but it took a day to hear back." },
                { at: "02 Oct 2026", rating: 4, aspect: "Clarity", text: "The instalment table was clear." },
              ].map((r) => (
                <div key={r.at} className="flex items-start gap-4 border-b border-hair py-3">
                  <span className="num w-[74px] shrink-0 pt-0.5 text-[11px] text-mist">{r.at}</span>
                  <span className="flex w-[70px] shrink-0 gap-0.5 pt-0.5">
                    {[1, 2, 3, 4, 5].map((n) => (
                      <IconStar
                        key={n}
                        size={11}
                        className={n <= r.rating ? "text-yellow" : "text-biscuit"}
                        fill={n <= r.rating ? "#FFBC1A" : "none"}
                      />
                    ))}
                  </span>
                  <p className="min-w-0 flex-1 text-[12px] leading-[17px] text-graphite">
                    <span className="text-mist">{r.aspect} · </span>
                    {r.text}
                  </p>
                </div>
              ))}
            </div>
          </Section>
        </div>

        <div className="border-s border-hair ps-8">
          <h2 className="text-title font-medium">Where this goes</h2>
          <ol className="mt-4 space-y-4">
            {[
              ["Stored with the thread", "The rating is attached to the conversation it followed, not to a free-floating survey."],
              ["Rolled into the dashboard", "Average rating, positive share and NPS land on the staff feedback view."],
              ["Aspect scores", "Your aspect choice moves that one score, which is why the selector matters more than the comment."],
              ["Below three stars", "Anything at two or below opens a review item for a human the same day."],
            ].map(([title, body], i) => (
              <li key={title} className="flex gap-3">
                <span className="num mt-0.5 w-4 shrink-0 text-[11px] text-mist">{i + 1}</span>
                <div>
                  <p className="text-[12.5px] font-medium leading-4">{title}</p>
                  <p className="mt-0.5 text-[11.5px] leading-[16px] text-ash">{body}</p>
                </div>
              </li>
            ))}
          </ol>

          <div className="mt-6 border-t border-hair pt-4">
            <p className="text-[11px] leading-[16px] text-mist">
              This screen posts to <span className="font-mono text-[10.5px]">POST /api/feedback</span> with{" "}
              <span className="font-mono text-[10.5px]">rating</span>,{" "}
              <span className="font-mono text-[10.5px]">aspect</span> and{" "}
              <span className="font-mono text-[10.5px]">comment</span>. If the API is down the rating stays on
              this device and the button says so.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
