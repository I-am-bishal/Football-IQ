import type { ReactNode } from "react";

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-mist-100 sm:text-2xl">{title}</h1>
        {description && <p className="mt-1 max-w-2xl text-sm text-mist-400">{description}</p>}
      </div>
      {actions}
    </div>
  );
}
