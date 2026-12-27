
// @vitest-environment jsdom

import "@testing-library/jest-dom/vitest";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from "vitest";

import CommercePage from "./CommercePage";

const mocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  request: vi.fn(),
  addresses: vi.fn(),
  token: "test-token" as string | null,
}));

vi.mock("../../api/account", () => ({
  accountApi: {
    get: mocks.get,
    post: mocks.post,
    request: mocks.request,
  },
  getAddresses: mocks.addresses,
  getErrorMessage: (error: Error) => error.message,
}));

vi.mock("../auth/authStore", () => ({
  useAuthStore: (
    selector: (state: { token: string | null }) => unknown,
  ) => selector({ token: mocks.token }),
}));

const restaurant = {
  id: "R001",
  name: "Test Restaurant",
  cuisine: "South Indian",
  rating: 4.5,
  eta_minutes: 25,
};

const dish = {
  id: "D0001",
  restaurant_id: "R001",
  name: "Idli",
  price: 150,
  veg_type: "veg",
  allergens: ["gluten"],
  eligible: true,
  is_available: true,
  jain_friendly: true,
  spice_level: 1,
  rating: 4.5,
};

const address = {
  id: "address-1",
  label: "Home",
  city: "Bengaluru",
  address_line1: "Test address",
};

const emptyCart = {
  items: [],
  total_amount: 0,
  default_budget: 500,
  budget_limit: null,
  address,
};

const filledCart = {
  ...emptyCart,
  items: [
    {
      id: "item-1",
      dish_name: "Idli",
      quantity: 1,
      line_total: 150,
    },
  ],
  total_amount: 150,
};

describe("CommercePage", () => {
  beforeEach(() => {
    vi.resetAllMocks();

    mocks.token = "test-token";

    mocks.addresses.mockResolvedValue([address]);

    mocks.get.mockImplementation(
      async (path: string) => {
        if (path === "/restaurants") {
          return { data: [restaurant] };
        }

        if (path === "/restaurants/R001/menu") {
          return { data: [dish] };
        }

        if (path === "/cart") {
          return { data: emptyCart };
        }

        if (path === "/orders") {
          return { data: [] };
        }

        throw new Error(`Unexpected GET: ${path}`);
      },
    );
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("hides commerce for unauthenticated users", () => {
    mocks.token = null;

    render(<CommercePage />);

    expect(
      screen.queryByText("Order food"),
    ).not.toBeInTheDocument();
  });

  it("loads restaurants and preferred budget", async () => {
    render(<CommercePage />);

    expect(
      await screen.findByRole("button", {
        name: /Test Restaurant/,
      }),
    ).toBeInTheDocument();

    expect(
      screen.getByText(/Preferred budget: ₹500.00/),
    ).toBeInTheDocument();
  });

  it("disables checkout for an empty cart", async () => {
    render(<CommercePage />);

    await screen.findByRole("button", {
      name: /Test Restaurant/,
    });

    expect(
      screen.getByRole("button", {
        name: "Preview order",
      }),
    ).toBeDisabled();
  });

  it("loads menu and displays declared allergens", async () => {
    render(<CommercePage />);

    fireEvent.click(
      await screen.findByRole("button", {
        name: /Test Restaurant/,
      }),
    );

    expect(
      await screen.findByText("Idli"),
    ).toBeInTheDocument();

    expect(
      screen.getByText(/Declared allergens: gluten/),
    ).toBeInTheDocument();
  });

  it("adds a dish and updates the cart total", async () => {
    mocks.request.mockResolvedValue({
      data: filledCart,
    });

    render(<CommercePage />);

    fireEvent.click(
      await screen.findByRole("button", {
        name: /Test Restaurant/,
      }),
    );

    fireEvent.click(
      await screen.findByRole("button", {
        name: "Add to cart",
      }),
    );

    await waitFor(() => {
      expect(mocks.request).toHaveBeenCalledWith({
        method: "post",
        url: "/cart/items",
        data: {
          dish_id: "D0001",
          quantity: 1,
        },
      });
    });

    expect(
      await screen.findByText(/Total: ₹150.00/),
    ).toBeInTheDocument();
  });

  it("shows an order preview without placing an order", async () => {
    mocks.get.mockImplementation(
      async (path: string) => ({
        data:
          path === "/cart"
            ? filledCart
            : path === "/restaurants"
              ? [restaurant]
              : [],
      }),
    );

    mocks.post.mockResolvedValue({
      data: {
        id: "confirmation-1",
        total_amount: 150,
        eta_minutes: 25,
        expires_at: "2099-01-01T12:00:00Z",
        requires_reconfirmation: false,
        cart_snapshot: filledCart,
      },
    });

    render(<CommercePage />);

    const previewButton = screen.getByRole(
      "button",
      { name: "Preview order" },
    );

    await waitFor(() => {
      expect(previewButton).toBeEnabled();
    });

    fireEvent.click(previewButton);

    expect(
      await screen.findByText("Review order"),
    ).toBeInTheDocument();

    expect(mocks.post).toHaveBeenCalledWith(
      "/orders/preview",
    );

    expect(mocks.post).toHaveBeenCalledTimes(1);
  });

  it("displays backend errors", async () => {
    mocks.get.mockRejectedValue(
      new Error("Commerce service unavailable"),
    );

    render(<CommercePage />);

    expect(
      await screen.findByRole("alert"),
    ).toHaveTextContent(
      "Commerce service unavailable",
    );
  });
});
