import { Button as UIButton } from "./ui/button";

const variantMap = {
  primary: "default",
  secondary: "outline",
  blue: "default",
  danger: "destructive",
  ghost: "ghost",
};

export default function Button({
  children,
  variant = "primary",
  size = "md",
  loading = false,
  disabled = false,
  className = "",
  ...props
}) {
  return (
    <UIButton
      variant={variantMap[variant] || "default"}
      size={size}
      className={className}
      disabled={disabled || loading}
      {...props}
    >
      {loading && <div className="w-4 h-4 spinner" />}
      {children}
    </UIButton>
  );
}
