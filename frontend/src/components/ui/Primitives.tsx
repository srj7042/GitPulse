import React from "react";
import { cn } from "../../lib/utils";

export function Card({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      className={cn(
        "rounded-lg border border-[#27272A] bg-[#141417] text-[#FAFAFA]",
        className
      )}
    >
      {children}
    </div>
  );
}

type BadgeVariant = "default" | "success" | "danger" | "warning" | "accent" | "muted";

const BADGE_STYLES: Record<BadgeVariant, string> = {
  default: "border-[#27272A] bg-[#1C1C21] text-[#FAFAFA]",
  success: "border-[#22C55E]/30 bg-[#22C55E]/10 text-[#22C55E]",
  danger: "border-[#EF4444]/30 bg-[#EF4444]/10 text-[#EF4444]",
  warning: "border-[#F59E0B]/30 bg-[#F59E0B]/10 text-[#F59E0B]",
  accent: "border-[#8B5CF6]/30 bg-[#8B5CF6]/10 text-[#8B5CF6]",
  muted: "border-[#27272A] bg-transparent text-[#A1A1AA]",
};

export function Badge({
  variant = "default",
  className,
  children,
}: {
  variant?: BadgeVariant;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium",
        BADGE_STYLES[variant],
        className
      )}
    >
      {children}
    </span>
  );
}

export function Button({
  variant = "secondary",
  size = "md",
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md";
}) {
  const variants = {
    primary: "bg-[#8B5CF6] text-[#FAFAFA] hover:bg-[#7C3AED] border border-transparent",
    secondary: "bg-[#141417] text-[#FAFAFA] border border-[#27272A] hover:bg-[#1C1C21]",
    ghost: "bg-transparent text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#1C1C21] border border-transparent",
    danger: "bg-[#EF4444]/10 text-[#EF4444] border border-[#EF4444]/30 hover:bg-[#EF4444]/20",
  };
  const sizes = {
    sm: "h-8 px-2.5 text-xs",
    md: "h-9 px-3.5 text-sm",
  };
  return (
    <button
      {...props}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-md font-medium transition-colors disabled:opacity-50 disabled:pointer-events-none",
        variants[variant],
        sizes[size],
        className
      )}
    />
  );
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
}: {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <Card className="flex flex-col items-center justify-center p-10 text-center">
      <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg border border-[#27272A] bg-[#101012]">
        <Icon className="h-5 w-5 text-[#A1A1AA]" />
      </div>
      <h3 className="text-sm font-medium text-[#FAFAFA]">{title}</h3>
      <p className="mt-1 max-w-md text-xs text-[#A1A1AA]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </Card>
  );
}

export function DiffViewer({ patch }: { patch?: string | null }) {
  if (!patch) {
    return (
      <div className="px-4 py-3 text-xs text-[#A1A1AA]">
        Binary file or diff unavailable from GitHub API.
      </div>
    );
  }
  const lines = patch.split("\n");
  return (
    <div className="overflow-x-auto bg-[#09090B] font-mono text-xs leading-5">
      {lines.map((line, idx) => {
        let cls = "text-[#A1A1AA]";
        if (line.startsWith("+") && !line.startsWith("+++")) {
          cls = "bg-[#22C55E]/10 text-[#4ADE80]";
        } else if (line.startsWith("-") && !line.startsWith("---")) {
          cls = "bg-[#EF4444]/10 text-[#F87171]";
        } else if (line.startsWith("@@")) {
          cls = "bg-[#8B5CF6]/10 text-[#A78BFA]";
        }
        return (
          <div key={idx} className={cn("whitespace-pre px-4 py-0.5", cls)}>
            {line || " "}
          </div>
        );
      })}
    </div>
  );
}
