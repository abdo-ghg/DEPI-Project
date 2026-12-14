"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { ChatSurface } from "@/components/chat-surface";

function ClientChatInner() {
  const params = useSearchParams();
  const productId = params.get("product_id") || undefined;
  return (
    <div className="-mx-10 -mb-14 -mt-7">
      <ChatSurface variant="client" initialProductId={productId} />
    </div>
  );
}

export default function ChatPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-mist">Loading chat…</div>}>
      <ClientChatInner />
    </Suspense>
  );
}
