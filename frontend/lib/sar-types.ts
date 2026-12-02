// Shared SAR template types — used by /sar (report) and /events (data entry).
export type Param = {
  id: string;
  key: string;
  label: string;
  field_type: string;
  order: number;
  data_source?: string;
  weight?: number | string | null;
  cap?: number | string | null;
  rule?: any;
  requires_evidence?: boolean;
  verifier_role?: string;
};

export type Section = {
  id?: string;
  key: string;
  title: string;
  max_marks?: number | string | null;
  help_text?: string;
  group_meta?: Record<string, { title?: string; max?: string | number; help?: string }>;
  parameters: Param[];
};

export type Evidence = {
  id?: string;
  file_id?: string;
  name?: string;
  sha256?: string;
  url?: string;
  label?: string;
};

export type Value = {
  parameter: string;
  number?: string | number | null;
  amount_million?: string | number | null;
  option_value?: string;
  text?: string;
  rows?: any[];
  verified_score?: string | number | null;
  verifier_comment?: string;
  source?: string;
  evidence?: Evidence[];
};
