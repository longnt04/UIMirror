const API_BASE_URL = "http://localhost:3000";

export interface FigmaToken {
  access_token: string;
  user_id: string;
  refresh_token?: string;
  expires_in?: number;
}

export interface AuthStatus {
  isAuthenticated: boolean;
  figmaToken?: FigmaToken;
  user?: {
    id: string;
    name?: string;
    email?: string;
  };
}

class ApiService {
  // Auth related APIs
  async checkAuthStatus(): Promise<AuthStatus> {
    const response = await fetch(`${API_BASE_URL}/auth/status`, {
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
      },
    });

    if (!response.ok) {
      throw new Error("Failed to check auth status");
    }

    return response.json();
  }

  async logout(): Promise<void> {
    const response = await fetch(`${API_BASE_URL}/auth/logout`, {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
      },
    });

    if (!response.ok) {
      throw new Error("Failed to logout");
    }
  }

  getLoginUrl(): string {
    return `${API_BASE_URL}/auth/login`;
  }

  // Figma API related
  async getFigmaUser(token: string) {
    const response = await fetch("https://api.figma.com/v1/me", {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    if (!response.ok) {
      throw new Error("Failed to fetch Figma user");
    }

    return response.json();
  }

  async getFigmaFiles(token: string) {
    // This would typically get user's team files
    // For now, we'll just return the user info which includes recent files
    const response = await fetch("https://api.figma.com/v1/me", {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    if (!response.ok) {
      throw new Error("Failed to fetch Figma files");
    }

    return response.json();
  }

  async getFigmaFile(fileId: string, token: string) {
    const response = await fetch(`https://api.figma.com/v1/files/${fileId}`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    if (!response.ok) {
      throw new Error("Failed to fetch Figma file");
    }

    return response.json();
  }

  async getFigmaFileImages(fileId: string, nodeIds: string[], token: string) {
    const nodeIdsParam = nodeIds.join(",");
    const response = await fetch(
      `https://api.figma.com/v1/images/${fileId}?ids=${nodeIdsParam}&format=png&scale=1`,
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    );

    if (!response.ok) {
      throw new Error("Failed to fetch Figma file images");
    }

    return response.json();
  }

  // Fetch specific node from Figma file
  async getFigmaNode(fileId: string, nodeId: string, token: string) {
    const response = await fetch(
      `https://api.figma.com/v1/files/${fileId}/nodes?ids=${nodeId}`,
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    );

    if (!response.ok) {
      throw new Error("Failed to fetch Figma node");
    }

    return response.json();
  }

  // Fetch node image from Figma file
  async getFigmaNodeImage(fileId: string, nodeId: string, token: string) {
    const response = await fetch(
      `https://api.figma.com/v1/images/${fileId}?ids=${nodeId}&format=png&scale=1`,
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    );

    if (!response.ok) {
      throw new Error("Failed to fetch Figma node image");
    }

    return response.json();
  }

  // Parse Figma URL to extract file key and node ID
  parseFigmaUrl(url: string): {
    fileKey: string | null;
    nodeId: string;
    apiNodeId: string;
  } {
    const fileMatch = url.match(/\/design\/([a-zA-Z0-9]+)/);
    const fileKey = fileMatch ? fileMatch[1] : null;
    const nodeMatch = url.match(/node-id=([\d\-]+)/);
    const nodeId = nodeMatch ? nodeMatch[1] : "";
    const apiNodeId = nodeId.replace(/-/g, ":");
    return { fileKey, nodeId, apiNodeId };
  }

  async compareImagesFromUrls(figmaUrl: string, htmlUrl: string) {
    const response = await fetch(`${API_BASE_URL}/api/comparison/urls`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        figma_url: figmaUrl,
        html_url: htmlUrl,
      }),
    });

    if (!response.ok) {
      throw new Error("Failed to compare images");
    }

    return response.json();
  }

  async compareImagesFromFiles(figmaFile: File, htmlFile: File) {
    const formData = new FormData();
    formData.append("figma_image", figmaFile);
    formData.append("html_image", htmlFile);

    const response = await fetch(`${API_BASE_URL}/api/comparison/upload`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      throw new Error("Failed to compare images");
    }

    return response.json();
  }

  async compareImagesCombined(figmaFile: File, htmlFile: File) {
    const formData = new FormData();
    formData.append("figma_image", figmaFile);
    formData.append("html_image", htmlFile);

    const response = await fetch(`${API_BASE_URL}/api/comparison/combined`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      throw new Error("Failed to compare images (combined)");
    }

    return response.json();
  }

  async advancedCompare(
    figmaFile: File,
    htmlFile: File,
    figmaTokens?: any,
    htmlCss?: any
  ) {
    const formData = new FormData();
    formData.append("figma_image", figmaFile);
    formData.append("html_image", htmlFile);

    if (figmaTokens) {
      formData.append("figma_tokens", JSON.stringify(figmaTokens));
    }

    if (htmlCss) {
      formData.append("html_css", JSON.stringify(htmlCss));
    }

    const response = await fetch(`${API_BASE_URL}/api/v1/advanced/compare`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      throw new Error("Failed to compare images with advanced metrics");
    }

    return response.json();
  }

  // Figma Analysis APIs
  async analyzeFigmaNode(nodeData: any) {
    const response = await fetch(
      `${API_BASE_URL}/api/figma-analysis/analyze-node`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(nodeData),
      }
    );

    if (!response.ok) {
      throw new Error("Failed to analyze Figma node");
    }

    return response.json();
  }

  async analyzeHTML(html: string) {
    const response = await fetch(
      `${API_BASE_URL}/api/figma-analysis/analyze-html`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ html }),
      }
    );

    if (!response.ok) {
      throw new Error("Failed to analyze HTML");
    }

    return response.json();
  }

  async compareElements(figmaNodeData: any, html: string) {
    const response = await fetch(`${API_BASE_URL}/api/figma-analysis/compare`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        figma_node_data: figmaNodeData,
        html: html,
      }),
    });

    if (!response.ok) {
      throw new Error("Failed to compare elements");
    }

    return response.json();
  }

  // Layout Comparison APIs
  async compareLayout(
    figmaNodeData: any,
    html: string,
    css: string,
    figmaScreenshotUrl?: string
  ) {
    const response = await fetch(
      `${API_BASE_URL}/api/layout-comparison/compare`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          figma_node_data: figmaNodeData,
          html: html,
          css: css,
          figma_screenshot_url: figmaScreenshotUrl,
        }),
      }
    );

    if (!response.ok) {
      throw new Error("Failed to compare layout");
    }

    return response.json();
  }

  async redrawScreenshot(
    screenshot: string,
    matches: any[],
    showMatched: boolean = true,
    showMissing: boolean = true,
    showExtra: boolean = true
  ) {
    const response = await fetch(
      `${API_BASE_URL}/api/layout-comparison/redraw-screenshot`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          screenshot,
          matches,
          show_matched: showMatched,
          show_missing: showMissing,
          show_extra: showExtra,
        }),
      }
    );

    if (!response.ok) {
      throw new Error("Failed to redraw screenshot");
    }

    return response.json();
  }
}

export const apiService = new ApiService();
