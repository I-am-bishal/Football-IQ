import { useEffect, useState } from "react";
import { RotateCcw, Search, SlidersHorizontal } from "lucide-react";
import { Button, Card, Field, Select, TextInput } from "@/design-system";
import type { FilterOptions, PlayerFilters, PositionGroup } from "@/types";

interface Props {
  options?: FilterOptions;
  filters: PlayerFilters;
  onChange: (patch: PlayerFilters) => void;
  onReset: () => void;
  activeCount: number;
  showSearch?: boolean;
}

/** Numeric input that only commits a valid number (or empty) to the URL. */
function NumberField({
  label,
  value,
  onCommit,
  placeholder,
  min = 0,
  max,
}: {
  label: string;
  value: number | undefined;
  onCommit: (v: number | undefined) => void;
  placeholder?: string;
  min?: number;
  max?: number;
}) {
  const [text, setText] = useState(value == null ? "" : String(value));
  useEffect(() => setText(value == null ? "" : String(value)), [value]);
  return (
    <Field label={label}>
      <TextInput
        inputMode="decimal"
        type="number"
        min={min}
        max={max}
        placeholder={placeholder}
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          if (e.target.value === "") return onCommit(undefined);
          const n = Number(e.target.value);
          if (Number.isFinite(n) && n >= min && (max == null || n <= max)) onCommit(n);
        }}
      />
    </Field>
  );
}

export function FilterBar({ options, filters, onChange, onReset, activeCount, showSearch }: Props) {
  const clubs = options?.clubs.filter((c) => filters.leagueId == null || c.leagueId === filters.leagueId) ?? [];
  const [q, setQ] = useState(filters.q ?? "");
  useEffect(() => setQ(filters.q ?? ""), [filters.q]);

  useEffect(() => {
    if (!showSearch || q === (filters.q ?? "")) return;
    const t = setTimeout(() => onChange({ q: q.trim() || undefined }), 300);
    return () => clearTimeout(t);
  }, [q, showSearch, filters.q, onChange]);

  return (
    <Card className="p-4 sm:p-5">
      {showSearch && (
        <div className="mb-4">
          <Field label="Search players or clubs">
            <TextInput
              icon={<Search className="h-4 w-4" aria-hidden />}
              placeholder="Try Erling Haaland, Real Madrid, Premier League…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              aria-label="Search players or clubs"
            />
          </Field>
        </div>
      )}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-8">
        <Field label="League">
          <Select
            value={filters.leagueId ?? ""}
            onChange={(e) => onChange({ leagueId: e.target.value ? Number(e.target.value) : undefined, clubId: undefined })}
          >
            <option value="">All leagues</option>
            {options?.leagues.map((l) => (
              <option key={l.id} value={l.id}>
                {l.name}
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Club">
          <Select value={filters.clubId ?? ""} onChange={(e) => onChange({ clubId: e.target.value ? Number(e.target.value) : undefined })}>
            <option value="">All clubs</option>
            {clubs.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Position">
          <Select
            value={filters.position ?? ""}
            onChange={(e) => onChange({ position: (e.target.value || undefined) as PositionGroup | undefined })}
          >
            <option value="">All positions</option>
            {options?.positions.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Nationality">
          <Select value={filters.nationality ?? ""} onChange={(e) => onChange({ nationality: e.target.value || undefined })}>
            <option value="">All nationalities</option>
            {options?.nationalities.map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </Select>
        </Field>
        <NumberField label="Min age" value={filters.ageMin} onCommit={(v) => onChange({ ageMin: v })} placeholder="16" min={15} max={45} />
        <NumberField label="Max age" value={filters.ageMax} onCommit={(v) => onChange({ ageMax: v })} placeholder="40" min={15} max={45} />
        <NumberField
          label="Min (€M)"
          value={filters.valueMin != null ? filters.valueMin / 1e6 : undefined}
          onCommit={(v) => onChange({ valueMin: v == null ? undefined : v * 1e6 })}
          placeholder="0"
        />
        <NumberField
          label="Max (€M)"
          value={filters.valueMax != null ? filters.valueMax / 1e6 : undefined}
          onCommit={(v) => onChange({ valueMax: v == null ? undefined : v * 1e6 })}
          placeholder="Any"
        />
      </div>
      <div className="mt-3.5 flex items-center justify-between border-t border-ink-700/45 pt-3">
        <p className="inline-flex items-center gap-2 font-mono text-[11px] text-mist-400">
          <SlidersHorizontal className="h-3 w-3 text-accent-400" aria-hidden />
          {activeCount ? (
            <span>
              <span className="font-semibold text-accent-300">{activeCount}</span> filter{activeCount > 1 ? "s" : ""} active
            </span>
          ) : (
            "No filters applied"
          )}
        </p>
        <Button size="sm" variant="ghost" onClick={onReset} disabled={!activeCount} icon={<RotateCcw className="h-3.5 w-3.5" aria-hidden />}>
          Reset
        </Button>
      </div>
    </Card>
  );
}
