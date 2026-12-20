import { toast } from "sonner";

export async function copyToClipboard(text: string, label: string): Promise<boolean> {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
    } else {
      const textarea = document.createElement("textarea");
      textarea.value = text;
      textarea.style.position = "fixed";
      textarea.style.opacity = "0";
      document.body.appendChild(textarea);
      textarea.focus();
      textarea.select();
      const copied = document.execCommand("copy");
      document.body.removeChild(textarea);
      if (!copied) {
        throw new Error("Copy command returned false");
      }
    }
    toast.success(`${label} copied to clipboard`);
    return true;
  } catch {
    toast.error(`Unable to copy ${label.toLowerCase()}. Please copy manually.`);
    return false;
  }
}
