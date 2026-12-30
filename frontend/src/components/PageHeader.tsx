import type { ReactNode } from "react";
import { SplitText } from "@/components/fx/SplitText";

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-gradient text-2xl font-semibold tracking-tight sm:text-3xl"><SplitText text={title} />
        </h1>
        {description && <p className="mt-1 max-w-2xl text-sm text-mist-400">{description}</p>}
      </div>
      {actions}
    </div>
  );
}
