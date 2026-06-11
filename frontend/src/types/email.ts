export type EmailCategory =
  | "inbox"
  | "important"
  | "follow_up"
  | "needs_reply"
  | "newsletter"
  | "finance"
  | "legal"
  | "hr"
  | "sales"
  | "support"
  | "other";

export interface ReplySuggestion {
  model: string;
  generatedAt: string;
  content: string;
  confidence: number;
}

export interface EmailMessage {
  id: string;
  threadId: string;
  from: string;
  subject: string;
  snippet: string;
  receivedAt: string;
  category: EmailCategory;
  replyable: boolean;
  replySuggestion?: ReplySuggestion;
}
