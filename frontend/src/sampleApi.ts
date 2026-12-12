/** Client-side sample API for the hosted SCOPE app (no FastAPI / ML binaries). */

const cache = new Map<string, Promise<any>>();

function load<T>(name: string): Promise<T> {
  const key = `/sample-data/${name}`;
  if (!cache.has(key)) {
    cache.set(
      key,
      fetch(key).then(async (res) => {
        if (!res.ok) throw new Error(`Sample fixture missing: ${name}`);
        return res.json();
      }),
    );
  }
  return cache.get(key) as Promise<T>;
}

function tokenize(q: string): string[] {
  return q
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter((t) => t.length > 2);
}

function scorePassage(text: string, tokens: string[]): number {
  const hay = text.toLowerCase();
  let score = 0;
  for (const t of tokens) {
    if (hay.includes(t)) score += 1 + Math.min(3, (hay.split(t).length - 1) * 0.15);
  }
  return score;
}

/** Prefer a concrete sentence from the passage; skip synthetic banner headings. */
function pickSnippet(text: string, tokens: string[]): string {
  const cleaned = text
    .replace(/^#\s*SYNTHETIC DOCUMENT[^\n]*/gim, "")
    .replace(/^#\s*Official source extract[^\n]*/gim, "")
    .trim();
  const sentences = cleaned
    .split(/(?<=[.!?])\s+/)
    .map((s) => s.replace(/^#+\s*/, "").trim())
    .filter((s) => s.length > 40 && !/SYNTHETIC DOCUMENT/i.test(s));
  if (!sentences.length) {
    return cleaned.replace(/\s+/g, " ").slice(0, 280);
  }
  let best = sentences[0];
  let bestScore = -1;
  for (const s of sentences) {
    const sc = scorePassage(s, tokens);
    if (sc > bestScore) {
      bestScore = sc;
      best = s;
    }
  }
  return best.slice(0, 320);
}

export const sampleApi = {
  health: async () => ({ status: "ok", mode: "sample" }),

  dashboard: () => load<any>("dashboard.json"),

  orders: async (limit = 50) => {
    const data = await load<any>("orders.json");
    return { ...data, items: (data.items || []).slice(0, limit) };
  },

  order: async (id: number) => {
    const byId = await load<Record<string, any>>("orders_by_id.json");
    const row = byId[String(id)];
    if (!row) throw new Error("Order not found");
    return row;
  },

  vendors: () => load<any>("vendors.json"),

  vendorSegments: () => load<any>("vendor_segments.json"),

  shap: () => load<any>("shap.json"),

  evidence: () => load<any>("evidence.json"),

  anomaly: async (orderId: number) => {
    const byId = await load<Record<string, any>>("anomalies.json");
    const row = byId[String(orderId)];
    if (!row) throw new Error("Order not found");
    return row;
  },

  predictLate: async (order_id: number) => {
    const order = await sampleApi.order(order_id);
    const hist = Number(order.vendor_hist_late_rate ?? 0.12);
    const late = Number(order.is_late ?? 0);
    // Align the hosted proxy with the known historical outcome when present.
    const proba = late
      ? Math.min(0.92, Math.max(0.55, 0.55 + hist * 0.35))
      : Math.min(0.45, Math.max(0.04, hist * 0.85));
    return {
      order_id,
      late_probability: proba,
      late_prediction: Number(proba >= 0.5),
      model: "sample_historical_proxy",
      sample_data: true,
      note: "Hosted app uses historical shipment proxies; trained model binaries are not bundled.",
    };
  },

  predictDuration: async (order_id: number) => {
    const order = await sampleApi.order(order_id);
    const pred = Number(order.delivery_duration_days ?? order.planned_lead_days ?? 90);
    return {
      order_id,
      predicted_duration_days: pred,
      model: "sample_historical_proxy",
      prediction_basis: "historical_outcome",
      low_confidence: true,
      sample_data: true,
    };
  },

  predictInventoryStockout: async (order_id: number) => {
    const order = await sampleApi.order(order_id);
    const flag = Number(order.Inventory_Stockout_Flag ?? 0);
    const probability = flag ? 0.72 : 0.18;
    return {
      order_id,
      stockout_probability: probability,
      stockout_prediction: Number(probability >= 0.5),
      model: "sample_historical_proxy",
      prediction_basis: "inventory_flag_proxy",
      low_confidence: true,
      sample_data: true,
    };
  },

  ragQuery: async (query: string) => {
    const passages = await load<Array<{ doc: string; path: string; text: string }>>("rag_passages.json");
    const tokens = tokenize(query);
    const ranked = passages
      .map((p) => ({ ...p, score: scorePassage(p.text, tokens) }))
      .filter((p) => p.score > 0)
      .sort((a, b) => b.score - a.score)
      .slice(0, 5);

    const citations = ranked.map((p, i) => ({
      index: i + 1,
      chunk_id: `sample-chunk-${i + 1}`,
      document_id: p.doc,
      file_name: p.doc,
      document_type: /SYNTHETIC/i.test(p.doc) ? "synthetic" : "official",
      section: "body",
      page: String(i + 1),
      source: p.path,
      score: Number(p.score.toFixed(3)),
      synthetic: /SYNTHETIC/i.test(p.doc),
    }));

    const bullets = ranked.map((p, i) => {
      const snippet = pickSnippet(p.text, tokens);
      return `- ${snippet} [${p.doc}#chunk-${i + 1}]`;
    });

    const answer =
      bullets.length === 0
        ? "Insufficient grounded evidence was found in the document index."
        : `${bullets.join("\n")}\n\nRetrieved passages may include clearly labelled synthetic documents.`;

    return {
      query,
      answer,
      citations,
      retrieval_mode: "sample_keyword",
      retrieval_components: ["sample_keyword", "fixture_corpus"],
      grounded: bullets.length > 0,
      generator: "sample_fixture",
      sample_data: true,
    };
  },

  uploadDocument: async (file: File) => ({
    saved_name: file.name,
    indexed_name: `sample_${file.name}`,
    pages: null,
    indexed_documents: 1,
    indexed_chunks: 1,
    reindex: { n_documents: 1, n_chunks: 1 },
    sample_data: true,
    detail:
      "Upload is simulated in the hosted sample app. Run the FastAPI backend locally to index real documents.",
  }),

  runInvestigation: async (query: string, order_id?: number) => {
    const template = await load<any>("investigation_template.json");
    const oid = order_id ?? template.order_id ?? 1;
    let order: any = null;
    try {
      order = await sampleApi.order(Number(oid));
    } catch {
      order = null;
    }
    const late = await sampleApi.predictLate(Number(oid)).catch(() => null);
    const duration = await sampleApi.predictDuration(Number(oid)).catch(() => null);
    const anomaly = await sampleApi.anomaly(Number(oid)).catch(() => null);
    const rag = await sampleApi.ragQuery(query);

    const anomalyScore = anomaly ? Number(anomaly.anomaly_score) : null;
    const isAnomaly = anomaly ? Number(anomaly.is_anomaly) : null;

    return {
      ...template,
      order_id: Number(oid),
      status: "completed",
      ml_findings: {
        vendor: order?.Vendor ?? template.report?.observations?.vendor ?? null,
        country: order?.Country ?? template.report?.observations?.country ?? null,
        shipment_mode: order?.Shipment_Mode ?? template.report?.observations?.shipment_mode ?? null,
        late_probability: late?.late_probability ?? null,
        late_prediction: late?.late_prediction ?? null,
        predicted_duration_days: duration?.predicted_duration_days ?? null,
        anomaly_score: anomalyScore,
        is_anomaly: isAnomaly,
        actual_is_late: order?.is_late == null ? null : Number(order.is_late),
        duration_low_confidence: true,
        unusual_shipment_profile: anomaly
          ? {
              score: anomalyScore,
              is_anomaly: isAnomaly,
              label: anomaly.signal_type || "unusual_shipment_profile",
            }
          : null,
      },
      document_findings: {
        answer: rag.answer,
        claims: [],
        claim_verification: template.document_findings?.claim_verification,
        citations: rag.citations,
      },
      evidence_ids: template.evidence_ids,
      checker_result: template.checker_result,
      report: {
        ...(template.report || {}),
        query,
        order_id: Number(oid),
        observations: order
          ? {
              vendor: order.Vendor,
              country: order.Country,
              shipment_mode: order.Shipment_Mode,
              actual_is_late_if_known: order.is_late,
            }
          : template.report?.observations,
      },
      sample_data: true,
    };
  },
};

export const usingSampleData =
  import.meta.env.VITE_USE_SAMPLE_DATA === "true" || import.meta.env.VITE_CURSOR_APP === "true";
