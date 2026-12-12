/** Hosted SCOPE app: ML predictions from trained SCOPE models (precomputed fixtures). */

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

async function mlFor(orderId: number) {
  const pack = await load<{ by_id: Record<string, any>; meta: any }>("ml_predictions.json");
  const row = pack.by_id[String(orderId)];
  if (!row) throw new Error("Order not found");
  return { row, meta: pack.meta };
}

export const sampleApi = {
  health: async () => ({ status: "ok", mode: "ml_fixtures" }),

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
    const { row } = await mlFor(orderId);
    if (!row.anomaly) throw new Error("Order not found");
    return row.anomaly;
  },

  predictLate: async (order_id: number) => {
    const { row } = await mlFor(order_id);
    return row.late;
  },

  predictDuration: async (order_id: number) => {
    const { row } = await mlFor(order_id);
    return row.duration;
  },

  predictInventoryStockout: async (order_id: number) => {
    const { row } = await mlFor(order_id);
    return row.inventory;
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
      "Upload is simulated in the hosted app. Run the FastAPI backend locally to index real documents.",
  }),

  runInvestigation: async (query: string, order_id?: number) => {
    const template = await load<any>("investigation_template.json");
    const oid = order_id ?? template.order_id ?? 1;
    const { row, meta } = await mlFor(Number(oid)).catch(() => ({ row: null, meta: null }));
    const rag = await sampleApi.ragQuery(query);
    const late = row?.late;
    const duration = row?.duration;
    const anomaly = row?.anomaly;
    const order = row?.order;

    return {
      ...template,
      order_id: Number(oid),
      status: "completed",
      ml_findings: {
        vendor: order?.Vendor ?? null,
        country: order?.Country ?? null,
        shipment_mode: order?.Shipment_Mode ?? null,
        late_probability: late?.late_probability ?? null,
        late_prediction: late?.late_prediction ?? null,
        predicted_duration_days: duration?.predicted_duration_days ?? null,
        anomaly_score: anomaly ? Number(anomaly.anomaly_score) : null,
        is_anomaly: anomaly ? Number(anomaly.is_anomaly) : null,
        actual_is_late: order?.is_late ?? null,
        duration_low_confidence: Boolean(duration?.low_confidence),
        model_meta: meta,
        unusual_shipment_profile: anomaly
          ? {
              score: Number(anomaly.anomaly_score),
              is_anomaly: Number(anomaly.is_anomaly),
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
        predictions: {
          late_probability: late?.late_probability,
          late_prediction: late?.late_prediction,
          predicted_duration_days: duration?.predicted_duration_days,
          unusual_shipment_profile: anomaly
            ? {
                score: Number(anomaly.anomaly_score),
                is_anomaly: Number(anomaly.is_anomaly),
                label: anomaly.signal_type || "unusual_shipment_profile",
              }
            : null,
        },
      },
      ml: true,
    };
  },
};

export const usingSampleData =
  import.meta.env.VITE_USE_SAMPLE_DATA === "true" || import.meta.env.VITE_CURSOR_APP === "true";
