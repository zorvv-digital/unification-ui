/** What the backend says when a call fails. Show `message` to the person. */
export class ApiError extends Error {
  constructor(
    /** HTTP status; 0 when the backend couldn't be reached. */
    readonly status: number,
    /** Code for the program, for example `limit_reached`. */
    readonly code: string,
    message: string,
    /** Text per form field. */
    readonly fields: Record<string, string> = {},
    /** Everything else in the answer, for example `limit` or `contact_id`. */
    readonly details: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ApiError";
  }

  static async from(response: Response): Promise<ApiError> {
    const body = await response.json().catch(() => ({}));
    const { error = "unknown", message, fields, ...details } = body;
    return new ApiError(
      response.status,
      error,
      message ?? `The server had a problem (${response.status}). Try again in a minute.`,
      fields,
      details,
    );
  }

  static wrap(cause: unknown): ApiError {
    if (cause instanceof ApiError) return cause;
    return new ApiError(
      0,
      "offline",
      "Can't reach the server. Check your internet connection and try again.",
    );
  }
}
