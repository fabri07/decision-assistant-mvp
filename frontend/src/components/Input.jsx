import { Input as UIInput } from "./ui/input";
import { Label } from "./ui/label";

export default function Input({ label, error, className = "", type = "text", ...props }) {
  return (
    <div className={className}>
      {label && <Label className="mb-1 block">{label}</Label>}
      <UIInput type={type} {...props} />
      {error && <p className="mt-1.5 text-xs text-red-400">{error}</p>}
    </div>
  );
}
