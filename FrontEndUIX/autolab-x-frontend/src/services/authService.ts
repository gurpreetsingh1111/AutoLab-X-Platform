import api from "./api";

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  fullName: string;
  email: string;
  password: string;
  role?: "researcher" | "admin" | "guest";
}

export interface User {
  id: string;
  fullName: string;
  email: string;
  role: "researcher" | "admin" | "guest";
  avatar?: string;
  department?: string;
  isActive: boolean;
  lastLogin?: string;
}

export interface AuthResponse {
  access: string;
  refresh: string;
  user: User;
}

export interface TokenRefreshResponse {
  access: string;
}

const authService = {
  /**
   * Login user with JWT
   */
  async login(credentials: LoginRequest): Promise<AuthResponse> {
    try {
      const response = await api.post<AuthResponse>("/auth/login/", credentials);

      // Store tokens
      localStorage.setItem("accessToken", response.data.access);
      localStorage.setItem("refreshToken", response.data.refresh);

      return response.data;
    } catch (error: any) {
      console.error("Login failed:", error);
      if (error.response?.status === 401) {
        throw new Error("Invalid email or password.");
      }
      throw new Error("Login failed. Please try again.");
    }
  },

  /**
   * Register new researcher
   */
  async register(data: RegisterRequest): Promise<AuthResponse> {
    try {
      const response = await api.post<AuthResponse>("/auth/register/", data);

      localStorage.setItem("accessToken", response.data.access);
      localStorage.setItem("refreshToken", response.data.refresh);

      return response.data;
    } catch (error: any) {
      console.error("Registration failed:", error);
      throw new Error(error.response?.data?.detail || "Registration failed.");
    }
  },

  /**
   * Get current authenticated user
   */
  async getCurrentUser(): Promise<User> {
    try {
      const response = await api.get<User>("/auth/me/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch current user:", error);
      throw new Error("Session expired or invalid.");
    }
  },

  /**
   * Refresh access token
   */
  async refreshToken(): Promise<string> {
    try {
      const refresh = localStorage.getItem("refreshToken");
      if (!refresh) throw new Error("No refresh token found.");

      const response = await api.post<TokenRefreshResponse>("/auth/refresh/", { refresh });

      localStorage.setItem("accessToken", response.data.access);
      return response.data.access;
    } catch (error) {
      console.error("Token refresh failed:", error);
      this.logout();
      throw new Error("Session expired. Please login again.");
    }
  },

  /**
   * Update user profile
   */
  async updateProfile(data: Partial<User>): Promise<User> {
    try {
      const response = await api.put<User>("/auth/me/", data);
      return response.data;
    } catch (error) {
      console.error("Profile update failed:", error);
      throw new Error("Failed to update profile.");
    }
  },

  /**
   * Change password
   */
  async changePassword(currentPassword: string, newPassword: string): Promise<void> {
    try {
      await api.post("/auth/change-password/", {
        currentPassword,
        newPassword,
      });
    } catch (error: any) {
      console.error("Password change failed:", error);
      throw new Error(error.response?.data?.detail || "Failed to change password.");
    }
  },

  /**
   * Logout user
   */
  logout(): void {
    localStorage.removeItem("accessToken");
    localStorage.removeItem("refreshToken");
    // Optional: Clear other user data
    localStorage.removeItem("user");
  },

  /**
   * Check if user is authenticated
   */
  isAuthenticated(): boolean {
    return !!localStorage.getItem("accessToken");
  },

  /**
   * Get current access token
   */
  getAccessToken(): string | null {
    return localStorage.getItem("accessToken");
  },

  /**
   * Get refresh token
   */
  getRefreshToken(): string | null {
    return localStorage.getItem("refreshToken");
  },
};

export default authService;