import { formatNumber } from "./format";
import { validateCreate } from "./validation";
import { NEXT_STATUSES } from "./workflow";

const valid = {
  title: "Broken streetlight",
  description: "",
  category: "maintenance" as const,
  priority: "high" as const,
  requester_name: "Fatima",
  requester_email: "fatima@example.ae",
};

describe("validateCreate", () => {
  it("accepts a valid request", () => {
    expect(validateCreate(valid)).toEqual({});
  });

  it("flags short titles and bad emails", () => {
    expect(validateCreate({ ...valid, title: "ab", requester_email: "nope" })).toEqual({
      title: "tooShort",
      requester_email: "invalidEmail",
    });
  });
});

describe("workflow", () => {
  it("never offers transitions out of terminal states", () => {
    expect(NEXT_STATUSES.closed).toEqual([]);
    expect(NEXT_STATUSES.cancelled).toEqual([]);
  });
});

describe("formatNumber", () => {
  it("uses Latin digits in Arabic for consistency with government portals", () => {
    expect(formatNumber(1234, "ar")).toMatch(/1[,٬]234/);
  });
});
