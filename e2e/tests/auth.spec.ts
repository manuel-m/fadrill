import { test, expect } from "@playwright/test";
import { getAccessToken } from "../lib/token-helper";

test.describe("Role-based access", () => {
  const API_BASE = process.env.API_BASE ?? "http://localhost:8002";

  test("admin can delete a task via API", async ({ request }) => {
    const token = await getAccessToken("admin", "admin");

    // Create a task first
    const createRes = await request.post(`${API_BASE}/api/tasks`, {
      headers: { Authorization: `Bearer ${token}` },
      data: { title: "Task to delete", priority: 1 },
    });
    expect(createRes.ok()).toBeTruthy();
    const task = await createRes.json();

    // Delete it
    const deleteRes = await request.delete(
      `${API_BASE}/api/tasks/${task.id}`,
      { headers: { Authorization: `Bearer ${token}` } },
    );
    expect(deleteRes.status()).toBe(204);
  });

  test("operator cannot delete a task via API", async ({ request }) => {
    const token = await getAccessToken("test_operator_001", "Test1234!");

    // Create a task as operator
    const createRes = await request.post(`${API_BASE}/api/tasks`, {
      headers: { Authorization: `Bearer ${token}` },
      data: { title: "Operator task", priority: 2 },
    });
    expect(createRes.ok()).toBeTruthy();
    const task = await createRes.json();

    // Try to delete — should be forbidden
    const deleteRes = await request.delete(
      `${API_BASE}/api/tasks/${task.id}`,
      { headers: { Authorization: `Bearer ${token}` } },
    );
    expect(deleteRes.status()).toBe(403);
  });

  test("multiple users can authenticate via Direct Access Grants", async () => {
    // Verify we can get tokens for several test users
    const users = [
      { username: "test_admin_001", password: "Test1234!" },
      { username: "test_operator_010", password: "Test1234!" },
      { username: "test_supervisor_020", password: "Test1234!" },
    ];

    for (const user of users) {
      const token = await getAccessToken(user.username, user.password);
      expect(token).toBeTruthy();
      expect(token.split(".")).toHaveLength(3); // valid JWT format
    }
  });
});
