import { render, screen } from "@testing-library/react";
import { Badge, Button, Stat, TextField } from "./index";

describe("Button", () => {
  it("is disabled and announces busy while loading", () => {
    render(<Button loading>Save</Button>);
    const button = screen.getByRole("button", { name: "Save" });
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("aria-busy", "true");
  });

  it("defaults to type=button so it never submits a form by accident", () => {
    render(<Button>Cancel</Button>);
    expect(screen.getByRole("button")).toHaveAttribute("type", "button");
  });
});

describe("TextField", () => {
  it("connects label, hint and error to the input", () => {
    render(<TextField label="Title" hint="Short summary" error="Title is required" required />);
    const input = screen.getByLabelText(/Title/);
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription("Short summary Title is required");
  });
});

describe("Stat", () => {
  it("exposes label and value as a description list", () => {
    render(<Stat label="Open requests" value={42} />);
    expect(screen.getByText("Open requests").tagName).toBe("DT");
    expect(screen.getByText("42").tagName).toBe("DD");
  });
});

describe("Badge", () => {
  it("renders its text (state is never colour-only)", () => {
    render(<Badge tone="danger">Breached</Badge>);
    expect(screen.getByText("Breached")).toBeInTheDocument();
  });
});
