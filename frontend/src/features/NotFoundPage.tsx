import { Compass } from "lucide-react";
import { Card, EmptyState, LinkButton } from "@/design-system";

export default function NotFoundPage() {
  return (
    <Card>
      <EmptyState
        icon={<Compass className="h-5 w-5" aria-hidden />}
        title="Page not found"
        description="That address doesn’t match anything in Football IQ."
        action={<LinkButton to="/" variant="primary">Back to dashboard</LinkButton>}
      />
    </Card>
  );
}
