"use client";

import { useEffect } from "react";

import { api, data, fileForm, saveFile, type Schemas } from "./client";
import { useAction, useList, useQuery } from "./query";

export type Product = Schemas["Product"];
export type ProductImport = Schemas["ProductImport"];
export type KnowledgeFile = Schemas["File"];
export type Instruction = Schemas["Instruction"];
export type Offer = Schemas["Offer"];
export type ProductFilters = { q?: string; category?: string };

const base = (wid: string) => `/api/v1/workspaces/${wid}`;
const products = (wid: string) => `${base(wid)}/products`;
const files = (wid: string) => `${base(wid)}/files`;
const instructions = (wid: string) => `${base(wid)}/instructions`;
const offers = (wid: string) => `${base(wid)}/offers`;

export function useProducts(wid: string, filters: ProductFilters = {}) {
  return useList(`${products(wid)}?${JSON.stringify(filters)}`, (cursor) =>
    data(
      api.GET("/api/v1/workspaces/{wid}/products", {
        params: { path: { wid }, query: { ...filters, cursor } },
      }),
    ),
  );
}

export function useAddProduct(wid: string) {
  return useAction(
    (body: Schemas["NewProduct"]) =>
      data(api.POST("/api/v1/workspaces/{wid}/products", { params: { path: { wid } }, body })),
    [products(wid)],
  );
}

/** Send only what changed; `null` empties a field. */
export function useChangeProduct(wid: string) {
  return useAction(
    ({ product_id, ...body }: Schemas["ProductChange"] & { product_id: string }) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/products/{product_id}", {
          params: { path: { wid, product_id } },
          body,
        }),
      ),
    [products(wid)],
  );
}

export function useSetProductImage(wid: string) {
  return useAction(
    ({ product_id, file }: { product_id: string; file: File }) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/products/{product_id}/image", {
          params: { path: { wid, product_id } },
          ...fileForm(file),
        }),
      ),
    [products(wid)],
  );
}

export function useDeleteProduct(wid: string) {
  return useAction(
    (product_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/products/{product_id}", {
          params: { path: { wid, product_id } },
        }),
      ),
    [products(wid), offers(wid)],
  );
}

/** Saves the empty CSV file to fill in. */
export function useImportTemplate(wid: string) {
  return useAction(async () => {
    const path = "/api/v1/workspaces/{wid}/products/import-template.csv";
    const { data: csv } = await api.GET(path, { params: { path: { wid } }, parseAs: "blob" });
    saveFile(csv as Blob, "products.csv");
  });
}

/** Starts the import. Give the answer's `import_id` to `useProductImport`. */
export function useImportProducts(wid: string) {
  return useAction((file: File) =>
    data(
      api.POST("/api/v1/workspaces/{wid}/products/import", {
        params: { path: { wid } },
        ...fileForm(file),
      }),
    ),
  );
}

/** The result of an import. Asks again every 2 seconds while it is running. */
export function useProductImport(wid: string, import_id: string | null) {
  const query = useQuery(import_id && `${base(wid)}/product-imports/${import_id}`, () =>
    data(
      api.GET("/api/v1/workspaces/{wid}/products/imports/{import_id}", {
        params: { path: { wid, import_id: import_id! } },
      }),
    ),
  );
  const { data: result, reload } = query;
  useEffect(() => {
    if (result?.status !== "running") return;
    const timer = setTimeout(() => void reload(), 2000);
    return () => clearTimeout(timer);
  }, [result, reload]);
  return query;
}

export function useFiles(wid: string) {
  return useList(files(wid), () =>
    data(api.GET("/api/v1/workspaces/{wid}/files", { params: { path: { wid } } })),
  );
}

export function useUploadFile(wid: string) {
  return useAction(
    (file: File) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/files", {
          params: { path: { wid } },
          ...fileForm(file),
        }),
      ),
    [files(wid)],
  );
}

export function useRenameFile(wid: string) {
  return useAction(
    ({ file_id, name }: { file_id: string; name: string }) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/files/{file_id}", {
          params: { path: { wid, file_id } },
          body: { name },
        }),
      ),
    [files(wid)],
  );
}

export function useDeleteFile(wid: string) {
  return useAction(
    (file_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/files/{file_id}", {
          params: { path: { wid, file_id } },
        }),
      ),
    [files(wid)],
  );
}

export function useInstructions(wid: string) {
  return useList(instructions(wid), () =>
    data(api.GET("/api/v1/workspaces/{wid}/instructions", { params: { path: { wid } } })),
  );
}

export function useAddInstruction(wid: string) {
  return useAction(
    (body: Schemas["NewInstruction"]) =>
      data(api.POST("/api/v1/workspaces/{wid}/instructions", { params: { path: { wid } }, body })),
    [instructions(wid)],
  );
}

export function useChangeInstruction(wid: string) {
  return useAction(
    ({ instruction_id, ...body }: Schemas["InstructionChange"] & { instruction_id: string }) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/instructions/{instruction_id}", {
          params: { path: { wid, instruction_id } },
          body,
        }),
      ),
    [instructions(wid)],
  );
}

export function useDeleteInstruction(wid: string) {
  return useAction(
    (instruction_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/instructions/{instruction_id}", {
          params: { path: { wid, instruction_id } },
        }),
      ),
    [instructions(wid)],
  );
}

export function useOffers(wid: string) {
  return useList(offers(wid), () =>
    data(api.GET("/api/v1/workspaces/{wid}/offers", { params: { path: { wid } } })),
  );
}

export function useAddOffer(wid: string) {
  return useAction(
    (body: Schemas["NewOffer"]) =>
      data(api.POST("/api/v1/workspaces/{wid}/offers", { params: { path: { wid } }, body })),
    [offers(wid)],
  );
}

export function useChangeOffer(wid: string) {
  return useAction(
    ({ offer_id, ...body }: Schemas["OfferChange"] & { offer_id: string }) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/offers/{offer_id}", {
          params: { path: { wid, offer_id } },
          body,
        }),
      ),
    [offers(wid)],
  );
}

export function useDeleteOffer(wid: string) {
  return useAction(
    (offer_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/offers/{offer_id}", {
          params: { path: { wid, offer_id } },
        }),
      ),
    [offers(wid)],
  );
}
