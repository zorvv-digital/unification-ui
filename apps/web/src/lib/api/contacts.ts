"use client";

import { api, data, saveFile, type Schemas } from "./client";
import { useAction, useList, useQuery } from "./query";

export type Contact = Schemas["Contact"];
export type ContactField = Schemas["ContactField"];
export type ContactFilters = { q?: string; channel?: Contact["channel"]; tag_id?: string };

const base = (wid: string) => `/api/v1/workspaces/${wid}`;
const contacts = (wid: string) => `${base(wid)}/contacts`;
const fields = (wid: string) => `${base(wid)}/contact-fields`;
/** A contact's name and phone are also in the inbox. */
const changedBy = (wid: string) => [contacts(wid), `${base(wid)}/conversations`];

export function useContacts(wid: string, filters: ContactFilters = {}) {
  return useList(`${contacts(wid)}?${JSON.stringify(filters)}`, (cursor) =>
    data(
      api.GET("/api/v1/workspaces/{wid}/contacts", {
        params: { path: { wid }, query: { ...filters, cursor } },
      }),
    ),
  );
}

export function useContact(wid: string, contact_id: string | null) {
  return useQuery(contact_id && `${contacts(wid)}/${contact_id}`, () =>
    data(
      api.GET("/api/v1/workspaces/{wid}/contacts/{contact_id}", {
        params: { path: { wid, contact_id: contact_id! } },
      }),
    ),
  );
}

/** `409 contact_exists`: `error.details.contact_id` is the existing one, for "Open". */
export function useAddContact(wid: string) {
  return useAction(
    (body: Schemas["NewContact"]) =>
      data(api.POST("/api/v1/workspaces/{wid}/contacts", { params: { path: { wid } }, body })),
    [contacts(wid)],
  );
}

/** Send only what changed. */
export function useChangeContact(wid: string) {
  return useAction(
    ({ contact_id, ...body }: Schemas["ContactChange"] & { contact_id: string }) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/contacts/{contact_id}", {
          params: { path: { wid, contact_id } },
          body,
        }),
      ),
    changedBy(wid),
  );
}

export function useDeleteContact(wid: string) {
  return useAction(
    (contact_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/contacts/{contact_id}", {
          params: { path: { wid, contact_id } },
        }),
      ),
    changedBy(wid),
  );
}

/** Saves the list with the same filters as a CSV file. */
export function useExportContacts(wid: string) {
  return useAction(async (filters: ContactFilters) => {
    const { data: csv } = await api.GET("/api/v1/workspaces/{wid}/contacts/export.csv", {
      params: { path: { wid }, query: filters },
      parseAs: "blob",
    });
    saveFile(csv as Blob, "contacts.csv");
  });
}

export function useContactFields(wid: string) {
  return useQuery(fields(wid), () =>
    data(api.GET("/api/v1/workspaces/{wid}/contact-fields", { params: { path: { wid } } })),
  );
}

export function useAddContactField(wid: string) {
  return useAction(
    (body: Schemas["NewContactField"]) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/contact-fields", { params: { path: { wid } }, body }),
      ),
    [fields(wid)],
  );
}

export function useChangeContactField(wid: string) {
  return useAction(
    ({ field_id, ...body }: Schemas["ContactFieldChange"] & { field_id: string }) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/contact-fields/{field_id}", {
          params: { path: { wid, field_id } },
          body,
        }),
      ),
    [fields(wid)],
  );
}

export function useDeleteContactField(wid: string) {
  return useAction(
    (field_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/contact-fields/{field_id}", {
          params: { path: { wid, field_id } },
        }),
      ),
    [fields(wid), contacts(wid)],
  );
}
