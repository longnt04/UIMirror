import { useState, useEffect } from "react";
import { apiService } from "../services/api";

interface FigmaToken {
  access_token: string;
  user_id: string;
  refresh_token?: string;
}

interface CodeEditorProps {
  figmaToken: FigmaToken;
}

// Helper functions for user-friendly display
const getScoreEmoji = (score: number): string => {
  if (score >= 0.9) return "Xuất sắc!";
  if (score >= 0.8) return "Rất tốt!";
  if (score >= 0.7) return "Tốt";
  if (score >= 0.6) return "Khá";
  if (score >= 0.5) return "Trung bình";
  return "Cần cải thiện";
};

const getScoreInterpretation = (score: number): string => {
  if (score >= 0.9)
    return "Code HTML của bạn khớp gần như hoàn hảo với thiết kế Figma!";
  if (score >= 0.8) return "Code HTML khớp rất tốt với thiết kế Figma";
  if (score >= 0.7)
    return "Code HTML khớp tốt với thiết kế, có thể cải thiện thêm";
  if (score >= 0.6)
    return "Code HTML khớp khá với thiết kế, cần điều chỉnh một số chi tiết";
  if (score >= 0.5)
    return "Code HTML khớp một phần với thiết kế, cần cải thiện thêm";
  return "Code HTML chưa khớp với thiết kế, cần điều chỉnh lại đáng kể";
};

const getUserFriendlyRecommendation = (metrics: any): string => {
  const issues = [];

  if (metrics.missing_in_html > 0) {
    issues.push(`thiếu ${metrics.missing_in_html} phần tử`);
  }

  if (metrics.extra_in_html > 0) {
    issues.push(`thừa ${metrics.extra_in_html} phần tử`);
  }

  if (metrics.average_iou < 0.7) {
    issues.push("vị trí và kích thước chưa chính xác");
  }

  if (issues.length === 0) {
    return "Layout của bạn đã khớp tốt với thiết kế Figma! Tiếp tục duy trì chất lượng này.";
  }

  const issueText = issues.join(", ");
  return `Code HTML của bạn có ${issueText}. Hãy xem chi tiết bên dưới để điều chỉnh cho chính xác hơn.`;
};

const getScoreColorClass = (score: number): string => {
  if (score >= 0.9) return "bg-green-100 text-green-800";
  if (score >= 0.7) return "bg-yellow-100 text-yellow-800";
  if (score >= 0.4) return "bg-orange-100 text-orange-800";
  return "bg-red-100 text-red-800";
};

const CodeEditor = ({ figmaToken }: CodeEditorProps) => {
  // States for FetchFigma
  const [fileUrl, setFileUrl] = useState("");
  const [nodeImage, setNodeImage] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // States for Figma node data
  const [figmaNodeData, setFigmaNodeData] = useState<any>(null);
  const [figmaAnalysis, setFigmaAnalysis] = useState<any>(null);

  // States for PasteComboCode
  const [html, setHtml] = useState("");
  const [css, setCss] = useState("");

  // State to track current step
  const [step, setStep] = useState<"fetch" | "code" | "compare">("fetch");

  // States for element comparison
  const [comparing, setComparing] = useState(false);
  const [comparisonResult, setComparisonResult] = useState<any>(null);

  // States for layout comparison (Phase 2)
  const [layoutComparing, setLayoutComparing] = useState(false);
  const [layoutResult, setLayoutResult] = useState<any>(null);
  const [showAnnotated, setShowAnnotated] = useState(true); // Default hiển thị bounding boxes
  const [visibleCategories, setVisibleCategories] = useState({
    matched: true,
    missing: true,
    extra: true,
  });
  const [filteredScreenshot, setFilteredScreenshot] = useState<string | null>(
    null
  );
  const [redrawing, setRedrawing] = useState(false);
  const [visibleTextIssues, setVisibleTextIssues] = useState(10); // Hiển thị 10 issues đầu tiên

  // Auto-redraw khi filter thay đổi
  useEffect(() => {
    const redrawWithFilter = async () => {
      if (!layoutResult || !showAnnotated) {
        setFilteredScreenshot(null);
        return;
      }

      // Nếu tất cả đều bật, dùng screenshot gốc
      if (
        visibleCategories.matched &&
        visibleCategories.missing &&
        visibleCategories.extra
      ) {
        setFilteredScreenshot(null);
        return;
      }

      try {
        setRedrawing(true);

        // Tạo combined matches list
        const allMatches = [
          ...(layoutResult.matches.matched_pairs || []),
          ...(layoutResult.matches.missing_in_html || []),
          ...(layoutResult.matches.extra_in_html || []),
        ];

        const result = await apiService.redrawScreenshot(
          layoutResult.html_info.screenshot,
          allMatches,
          visibleCategories.matched,
          visibleCategories.missing,
          visibleCategories.extra
        );

        setFilteredScreenshot(result.data.annotated_screenshot);
      } catch (error) {
        console.error("Error redrawing screenshot:", error);
      } finally {
        setRedrawing(false);
      }
    };

    redrawWithFilter();
  }, [visibleCategories, layoutResult, showAnnotated]);

  // Ẩn các states liên quan đến image comparison
  // const [htmlRenderImage, setHtmlRenderImage] = useState<string>("");
  // const [advancedComparing, setAdvancedComparing] = useState(false);
  // const [advancedResult, setAdvancedResult] = useState<any>(null);
  // const [showAdvanced, setShowAdvanced] = useState(false);

  const loadNode = async () => {
    try {
      setLoading(true);
      setError(null);
      setNodeImage("");
      setFigmaNodeData(null);
      setFigmaAnalysis(null);

      const { fileKey, nodeId, apiNodeId } = apiService.parseFigmaUrl(fileUrl);

      if (!fileKey) {
        throw new Error("URL không hợp lệ - không tìm thấy fileKey");
      }

      if (!nodeId) {
        throw new Error(
          "URL không có node-id. Vui lòng chọn một node cụ thể trong Figma và copy link"
        );
      }

      // Fetch node data để phân tích
      const nodeData = await apiService.getFigmaNode(
        fileKey,
        apiNodeId,
        figmaToken.access_token
      );

      // Lưu node data để sử dụng sau
      setFigmaNodeData(nodeData);

      // Phân tích node ngay
      const analysisResult = await apiService.analyzeFigmaNode(nodeData);
      setFigmaAnalysis(analysisResult.data);

      // Fetch image để hiển thị
      const imageData = await apiService.getFigmaNodeImage(
        fileKey,
        apiNodeId,
        figmaToken.access_token
      );

      const imageUrl = imageData.images[apiNodeId];

      if (!imageUrl) {
        throw new Error("Không tìm thấy hình ảnh cho node này");
      }

      setNodeImage(imageUrl);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Có lỗi xảy ra");
    } finally {
      setLoading(false);
    }
  };

  const compareElements = async () => {
    try {
      setComparing(true);
      setError(null);

      if (!figmaNodeData) {
        throw new Error("Không có dữ liệu Figma node để so sánh");
      }

      if (!html) {
        throw new Error("Vui lòng nhập HTML code");
      }

      console.log("Comparing elements...");

      // Gọi API so sánh phần tử
      const result = await apiService.compareElements(figmaNodeData, html);

      console.log("Element comparison result:", result);
      setComparisonResult(result.data);
      setStep("compare");
    } catch (err) {
      console.error("Comparison error:", err);
      setError(err instanceof Error ? err.message : "Lỗi khi so sánh phần tử");
    } finally {
      setComparing(false);
    }
  };

  const compareLayoutAdvanced = async () => {
    try {
      setLayoutComparing(true);
      setError(null);

      if (!figmaNodeData) {
        throw new Error("Không có dữ liệu Figma node để so sánh");
      }

      if (!html) {
        throw new Error("Vui lòng nhập HTML code");
      }

      console.log("Comparing layout (advanced)...");

      // Gửi URL trực tiếp cho backend fetch (tránh CORS)
      console.log("Figma screenshot URL:", nodeImage);

      // Gọi API so sánh layout với IoU matching
      const result = await apiService.compareLayout(
        figmaNodeData,
        html,
        css,
        nodeImage || undefined
      );

      console.log("Layout comparison result:", result);

      // Debug: Log text issues và screenshots
      if (result.data?.text_analysis?.text_issues) {
        console.log(
          "Text issues count:",
          result.data.text_analysis.text_issues.length
        );
        console.log(
          "Text issues with screenshots:",
          result.data.text_analysis.text_issues.map(
            (issue: any, idx: number) => ({
              index: idx,
              name: issue.figma_element?.name,
              hasHTMLScreenshot: !!issue.cropped_screenshot,
              hasFigmaScreenshot: !!issue.figma_cropped_screenshot,
              htmlScreenshotLength: issue.cropped_screenshot?.length || 0,
              figmaScreenshotLength:
                issue.figma_cropped_screenshot?.length || 0,
            })
          )
        );
      }

      setLayoutResult(result.data);
      // Có thể thêm modal hoặc section riêng để hiển thị
    } catch (err) {
      console.error("Layout comparison error:", err);
      setError(err instanceof Error ? err.message : "Lỗi khi so sánh layout");
    } finally {
      setLayoutComparing(false);
    }
  };

  // Render FetchFigma step
  const renderFetchStep = () => (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center py-8 px-4">
      <div className="bg-white rounded-lg shadow-lg w-full max-w-4xl p-6">
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-2xl font-bold">Fetch Figma Design</h2>
          {nodeImage && (
            <button
              onClick={() => setStep("code")}
              className="bg-green-600 hover:bg-green-700 text-white w-12 h-12 rounded-lg flex items-center justify-center focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500"
              title="Next: Paste HTML/CSS Code"
            >
              <span className="text-2xl">→</span>
            </button>
          )}
        </div>

        <div className="space-y-4">
          <div>
            <label
              htmlFor="figmaUrl"
              className="block text-sm font-medium text-gray-700 mb-2"
            >
              Figma URL
            </label>
            <input
              id="figmaUrl"
              type="text"
              value={fileUrl}
              onChange={(e) => setFileUrl(e.target.value)}
              placeholder="https://www.figma.com/design/XXXXXX/FileName?node-id=1-2"
              className="mt-1 block w-full rounded-lg border border-gray-300 px-4 py-3 text-sm focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
            />
          </div>

          <button
            onClick={() => loadNode()}
            disabled={loading || !fileUrl}
            className="w-full flex items-center justify-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:bg-gray-400"
          >
            {loading ? "Loading..." : "Fetch Design"}
          </button>

          {error && <div className="text-red-600 text-sm mt-2">{error}</div>}

          {nodeImage && (
            <div className="mt-6">
              <div className="border rounded-lg p-4 bg-gray-50 flex">
                <img
                  src={nodeImage}
                  alt="Figma design"
                  className="max-w-full h-auto rounded-lg shadow-md"
                  style={{ width: "auto", maxWidth: "100%" }}
                />
              </div>
            </div>
          )}

          {figmaAnalysis && (
            <div className="mt-6 bg-white rounded-lg border shadow-sm p-4">
              <h3 className="text-lg font-bold text-gray-800 mb-4">
                📊 Thống kê phần tử Figma
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-gray-600">Node Name:</span>
                  <span className="font-semibold">
                    {figmaAnalysis.node_name}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600">Node Type:</span>
                  <span className="font-semibold">
                    {figmaAnalysis.node_type}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600">Total Elements:</span>
                  <span className="text-xl font-bold text-blue-600">
                    {figmaAnalysis.total_elements}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600">Hierarchy Depth:</span>
                  <span className="font-semibold">
                    {figmaAnalysis.hierarchy_depth}
                  </span>
                </div>
              </div>

              <div className="mt-4">
                <h4 className="text-md font-semibold text-gray-800 mb-2">
                  Element Breakdown
                </h4>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                  {Object.entries(figmaAnalysis.element_counts).map(
                    ([key, value]: [string, any]) =>
                      value > 0 &&
                      key !== "total" && (
                        <div
                          key={key}
                          className="bg-gray-50 border rounded p-2"
                        >
                          <div className="text-xs text-gray-500">{key}</div>
                          <div className="text-lg font-bold text-gray-800">
                            {value}
                          </div>
                        </div>
                      )
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  // Render PasteComboCode step
  const renderCodeStep = () => (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center py-8 px-4">
      <div className="bg-white rounded-lg shadow-lg w-full max-w-4xl p-6">
        <div className="flex justify-between items-center mb-6">
          <button
            onClick={() => setStep("fetch")}
            className="bg-green-600 hover:bg-green-700 text-white w-12 h-12 rounded-lg flex items-center justify-center focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500"
            title="Back to Fetch Design"
          >
            <span className="text-2xl">←</span>
          </button>
          <h1 className="text-2xl font-bold text-gray-900">Code Editor</h1>
          <div className="w-12"></div>
        </div>

        {nodeImage && (
          <div className="mb-6">
            <h2 className="text-lg font-semibold mb-2 text-gray-800">
              Reference Design
            </h2>
            <div className="border rounded-lg p-4 bg-gray-50 flex">
              <img
                src={nodeImage}
                alt="Figma design"
                className="max-w-full h-auto shadow-md"
                style={{ width: "auto", maxWidth: "100%" }}
              />
            </div>
          </div>
        )}

        <div className="mt-4">
          <label className="block text-gray-700 font-medium mb-1">HTML</label>
          <textarea
            className="w-full h-40 border border-gray-300 rounded-md px-3 py-2 font-mono text-sm resize-none mb-2"
            placeholder="Paste HTML code..."
            value={html}
            onChange={(e) => setHtml(e.target.value)}
          />
        </div>

        <div className="mt-2">
          <label className="block text-gray-700 font-medium mb-1">CSS</label>
          <textarea
            className="w-full h-40 border border-gray-300 rounded-md px-3 py-2 font-mono text-sm resize-none"
            placeholder="Paste CSS code..."
            value={css}
            onChange={(e) => setCss(e.target.value)}
          />
        </div>

        <div className="mt-8">
          <h2 className="text-lg font-semibold mb-2 text-gray-800">Preview</h2>
          <div
            className="border rounded-md bg-white p-4 overflow-auto preview-container"
            style={{ maxHeight: "600px" }}
          >
            <div className="html-preview-content">
              <style dangerouslySetInnerHTML={{ __html: css }} />
              <div dangerouslySetInnerHTML={{ __html: html }} />
            </div>
          </div>
        </div>

        <div className="mt-6">
          <button
            onClick={compareElements}
            disabled={comparing || !html || !figmaNodeData}
            className="w-full flex items-center justify-center px-4 py-3 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:bg-gray-400"
          >
            {comparing ? "Đang so sánh..." : "So sánh phần tử với Figma Design"}
          </button>
          {error && <div className="text-red-600 text-sm mt-2">{error}</div>}
        </div>
      </div>
    </div>
  );

  // Render Compare Result step
  const renderCompareStep = () => (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center py-8 px-4">
      <div className="bg-white rounded-lg shadow-lg w-full max-w-6xl p-6">
        <div className="flex justify-between items-center mb-6">
          <button
            onClick={() => setStep("code")}
            className="bg-green-600 hover:bg-green-700 text-white w-12 h-12 rounded-lg flex items-center justify-center focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500"
            title="Back to Code Editor"
          >
            <span className="text-2xl">←</span>
          </button>
          <h1 className="text-2xl font-bold text-gray-900">
            Kết quả so sánh phần tử
          </h1>
          <div className="w-12"></div>
        </div>

        {comparisonResult && (
          <div className="space-y-6">
            {/* Comparison Summary */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-bold text-gray-800">
                  Tổng quan so sánh
                </h2>
                <div
                  className={`px-4 py-2 rounded-full font-semibold ${
                    comparisonResult.comparison.is_similar
                      ? "bg-green-100 text-green-800"
                      : "bg-red-100 text-red-800"
                  }`}
                >
                  {comparisonResult.comparison.is_similar
                    ? " Tương đồng"
                    : "Khác biệt"}
                </div>
              </div>

              <div className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                    <div className="text-sm text-gray-600 mb-1">
                      Figma Elements
                    </div>
                    <div className="text-3xl font-bold text-blue-600">
                      {comparisonResult.comparison.figma_total}
                    </div>
                  </div>
                  <div className="bg-purple-50 border border-purple-200 rounded-lg p-4">
                    <div className="text-sm text-gray-600 mb-1">
                      HTML Elements
                    </div>
                    <div className="text-3xl font-bold text-purple-600">
                      {comparisonResult.comparison.html_total}
                    </div>
                  </div>
                  <div className="bg-orange-50 border border-orange-200 rounded-lg p-4">
                    <div className="text-sm text-gray-600 mb-1">Difference</div>
                    <div className="text-3xl font-bold text-orange-600">
                      {comparisonResult.comparison.difference}
                    </div>
                  </div>
                </div>

                <div className="bg-gradient-to-r from-green-50 to-blue-50 border border-green-200 rounded-lg p-4">
                  <div className="flex justify-between items-center mb-2">
                    <span className="text-gray-700 font-medium">
                      Similarity Score:
                    </span>
                    <span
                      className={`text-2xl font-bold ${
                        comparisonResult.comparison.similarity_score >= 90
                          ? "text-green-600"
                          : comparisonResult.comparison.similarity_score >= 80
                          ? "text-yellow-600"
                          : "text-red-600"
                      }`}
                    >
                      {comparisonResult.comparison.similarity_score}%
                    </span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-3">
                    <div
                      className={`h-3 rounded-full transition-all ${
                        comparisonResult.comparison.similarity_score >= 90
                          ? "bg-green-500"
                          : comparisonResult.comparison.similarity_score >= 80
                          ? "bg-yellow-500"
                          : "bg-red-500"
                      }`}
                      style={{
                        width: `${comparisonResult.comparison.similarity_score}%`,
                      }}
                    ></div>
                  </div>
                </div>

                <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
                  <div className="text-lg font-semibold mb-2 text-gray-800">
                    {comparisonResult.comparison.grade} Grade
                  </div>
                  <p className="text-gray-700">
                    💡 {comparisonResult.comparison.recommendation}
                  </p>
                </div>
              </div>
            </div>

            {/* Figma Analysis */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h2 className="text-xl font-bold text-gray-800 mb-4">
                Figma Node Analysis
              </h2>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-gray-600">Node Name:</span>
                  <span className="font-semibold">
                    {comparisonResult.figma.node_name}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600">Node Type:</span>
                  <span className="font-semibold">
                    {comparisonResult.figma.node_type}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600">Total Elements:</span>
                  <span className="text-xl font-bold text-blue-600">
                    {comparisonResult.figma.total_elements}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-600">Hierarchy Depth:</span>
                  <span className="font-semibold">
                    {comparisonResult.figma.hierarchy_depth}
                  </span>
                </div>
              </div>

              {/* Element Breakdown */}
              <div className="mt-4">
                <h3 className="text-lg font-semibold text-gray-800 mb-3">
                  Element Breakdown
                </h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                  {Object.entries(
                    comparisonResult.comparison.figma_breakdown
                  ).map(
                    ([key, value]: [string, any]) =>
                      value > 0 && (
                        <div
                          key={key}
                          className="bg-gray-50 border rounded p-2"
                        >
                          <div className="text-xs text-gray-500">{key}</div>
                          <div className="text-lg font-bold text-gray-800">
                            {value}
                          </div>
                        </div>
                      )
                  )}
                </div>
              </div>
            </div>

            {/* HTML Analysis */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h2 className="text-xl font-bold text-gray-800 mb-4">
                HTML Analysis
              </h2>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-gray-600">Total Elements:</span>
                  <span className="text-xl font-bold text-purple-600">
                    {comparisonResult.html.total_elements}
                  </span>
                </div>
              </div>

              {/* Element Breakdown */}
              <div className="mt-4">
                <h3 className="text-lg font-semibold text-gray-800 mb-3">
                  Element Breakdown
                </h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                  {Object.entries(
                    comparisonResult.comparison.html_breakdown
                  ).map(
                    ([key, value]: [string, any]) =>
                      value > 0 && (
                        <div
                          key={key}
                          className="bg-gray-50 border rounded p-2"
                        >
                          <div className="text-xs text-gray-500">{key}</div>
                          <div className="text-lg font-bold text-gray-800">
                            {value}
                          </div>
                        </div>
                      )
                  )}
                </div>
              </div>
            </div>

            {/* Reference Image */}
            {nodeImage && (
              <div className="bg-white rounded-lg shadow-md p-6">
                <h2 className="text-xl font-bold text-gray-800 mb-4">
                  Figma Design Reference
                </h2>
                <div className="border rounded-lg p-4 bg-gray-50 flex justify-center">
                  <img
                    src={nodeImage}
                    alt="Figma design"
                    className="max-w-full h-auto shadow-md"
                    style={{ width: "auto", maxWidth: "100%" }}
                  />
                </div>
              </div>
            )}

            {/* Action Buttons */}
            <div className="flex gap-4 justify-center pt-4">
              <button
                onClick={() => setStep("code")}
                className="px-6 py-3 bg-gray-600 hover:bg-gray-700 text-white rounded-lg font-medium"
              >
                Chỉnh sửa lại Code
              </button>
              <button
                onClick={() => setStep("fetch")}
                className="px-6 py-3 bg-green-600 hover:bg-green-700 text-white rounded-lg font-medium"
              >
                Fetch Design mới
              </button>
              <button
                onClick={compareLayoutAdvanced}
                disabled={layoutComparing}
                className="px-6 py-3 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white rounded-lg font-medium disabled:opacity-50 disabled:cursor-not-allowed shadow-lg"
              >
                {layoutComparing
                  ? "Đang phân tích..."
                  : " So sánh Layout (IoU)"}
              </button>
            </div>

            {/* Layout Comparison Results (Phase 2) */}
            {layoutResult && (
              <div className="mt-8 border-t-4 border-indigo-500 pt-6">
                <h2 className="text-3xl font-bold mb-6 text-gray-800">
                  Kết Quả So Sánh Layout
                </h2>

                {/* Overall Score Card - User Friendly */}
                <div className="bg-gradient-to-br from-indigo-500 to-purple-600 text-white rounded-xl shadow-xl p-8 mb-6">
                  <div className="flex items-start justify-between mb-6">
                    <div>
                      <h3 className="text-3xl font-bold mb-2">
                        Độ Chính Xác Layout
                      </h3>
                      <p className="text-indigo-100 text-lg">
                        {getScoreInterpretation(
                          layoutResult.metrics.average_overall_score
                        )}
                      </p>
                    </div>
                    <div className="text-right">
                      <div className="text-7xl font-black mb-2">
                        {(
                          layoutResult.metrics.average_overall_score * 100
                        ).toFixed(0)}
                        <span className="text-4xl">%</span>
                      </div>
                      <div className="text-2xl">
                        {getScoreEmoji(
                          layoutResult.metrics.average_overall_score
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Progress Bar */}
                  <div className="bg-white/20 rounded-full h-4 overflow-hidden">
                    <div
                      className="bg-white h-full rounded-full transition-all duration-500 shadow-lg"
                      style={{
                        width: `${
                          layoutResult.metrics.average_overall_score * 100
                        }%`,
                      }}
                    ></div>
                  </div>
                </div>

                {/* User-Friendly Summary */}
                <div className="bg-blue-50 border-l-4 border-blue-500 p-6 rounded-r-lg mb-6">
                  <div className="flex items-start gap-3">
                    <svg
                      className="w-8 h-8 text-blue-600 flex-shrink-0"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                      />
                    </svg>
                    <div>
                      <h4 className="font-bold text-xl text-blue-900 mb-2">
                        Đánh Giá Tổng Quan
                      </h4>
                      <p className="text-blue-800 leading-relaxed text-lg">
                        {getUserFriendlyRecommendation(layoutResult.metrics)}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Simple Stats for Users - Now Interactive */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                  <div
                    onClick={() =>
                      setVisibleCategories((prev) => ({
                        ...prev,
                        matched: !prev.matched,
                      }))
                    }
                    className={`bg-white rounded-xl shadow-lg p-6 border-t-4 border-green-500 cursor-pointer transition-all hover:scale-105 ${
                      !visibleCategories.matched ? "opacity-50" : ""
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <svg
                        className="w-10 h-10 text-green-500"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                        />
                      </svg>
                      <span className="text-4xl font-bold text-green-600">
                        {layoutResult.metrics.matched_count}
                      </span>
                    </div>
                    <h4 className="text-gray-700 font-semibold text-lg">
                      Phần Tử Khớp
                    </h4>
                    <p className="text-gray-500 text-sm mt-1">
                      {visibleCategories.matched
                        ? "Đang hiển thị - Click để ẩn"
                        : "Đã ẩn - Click để hiện"}
                    </p>
                  </div>

                  <div
                    onClick={() =>
                      setVisibleCategories((prev) => ({
                        ...prev,
                        missing: !prev.missing,
                      }))
                    }
                    className={`bg-white rounded-xl shadow-lg p-6 border-t-4 border-orange-500 cursor-pointer transition-all hover:scale-105 ${
                      !visibleCategories.missing ? "opacity-50" : ""
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <svg
                        className="w-10 h-10 text-orange-500"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                        />
                      </svg>
                      <span className="text-4xl font-bold text-orange-600">
                        {layoutResult.metrics.missing_in_html}
                      </span>
                    </div>
                    <h4 className="text-gray-700 font-semibold text-lg">
                      Thiếu Trong Code
                    </h4>
                    <p className="text-gray-500 text-sm mt-1">
                      {visibleCategories.missing
                        ? "Đang hiển thị - Click để ẩn"
                        : "Đã ẩn - Click để hiện"}
                    </p>
                  </div>

                  <div
                    onClick={() =>
                      setVisibleCategories((prev) => ({
                        ...prev,
                        extra: !prev.extra,
                      }))
                    }
                    className={`bg-white rounded-xl shadow-lg p-6 border-t-4 border-red-500 cursor-pointer transition-all hover:scale-105 ${
                      !visibleCategories.extra ? "opacity-50" : ""
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <svg
                        className="w-10 h-10 text-red-500"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M12 6v6m0 0v6m0-6h6m-6 0H6"
                        />
                      </svg>
                      <span className="text-4xl font-bold text-red-600">
                        {layoutResult.metrics.extra_in_html}
                      </span>
                    </div>
                    <h4 className="text-gray-700 font-semibold text-lg">
                      Thừa Trong Code
                    </h4>
                    <p className="text-gray-500 text-sm mt-1">
                      {visibleCategories.extra
                        ? "Đang hiển thị - Click để ẩn"
                        : "Đã ẩn - Click để hiện"}
                    </p>
                  </div>
                </div>

                {/* HTML Screenshots - Original & Annotated */}
                {layoutResult.html_info.screenshot && (
                  <div className="bg-white rounded-xl shadow-lg border p-6 mb-6">
                    <h3 className="text-2xl font-bold mb-4 text-gray-800">
                      Xem Kết Quả Trực Quan
                    </h3>

                    <p className="text-gray-600 mb-4">
                      Bật/tắt chế độ "Hiển thị khung đánh dấu" để xem các phần
                      tử được đánh dấu với màu sắc khác nhau
                    </p>

                    {/* Tabs để toggle giữa original và annotated */}
                    <div className="flex gap-3 mb-4">
                      <button
                        onClick={() => setShowAnnotated(false)}
                        className={`px-6 py-3 rounded-lg font-semibold transition-all ${
                          !showAnnotated
                            ? "bg-blue-500 text-white shadow-lg"
                            : "bg-gray-100 text-gray-700 hover:bg-gray-200"
                        }`}
                      >
                        Giao diện gốc
                      </button>
                      <button
                        onClick={() => setShowAnnotated(true)}
                        className={`px-6 py-3 rounded-lg font-semibold transition-all ${
                          showAnnotated
                            ? "bg-blue-500 text-white shadow-lg"
                            : "bg-gray-100 text-gray-700 hover:bg-gray-200"
                        }`}
                      >
                        Hiển thị khung đánh dấu
                      </button>
                    </div>

                    <div className="border-2 rounded-lg p-4 bg-gray-50 relative">
                      {redrawing && (
                        <div className="absolute inset-0 bg-white/75 flex items-center justify-center rounded-lg z-10">
                          <div className="text-gray-600">Đang cập nhật...</div>
                        </div>
                      )}
                      <img
                        src={`data:image/png;base64,${
                          showAnnotated
                            ? filteredScreenshot ||
                              layoutResult.html_info.annotated_screenshot
                            : layoutResult.html_info.screenshot
                        }`}
                        alt={
                          showAnnotated
                            ? "Kết quả có đánh dấu"
                            : "Giao diện gốc"
                        }
                        className="w-full rounded shadow-sm"
                      />
                    </div>

                    {/* Legend khi hiển thị annotated */}
                    {showAnnotated && (
                      <div className="mt-4 p-5 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border-2 border-blue-200">
                        <h4 className="font-bold text-lg mb-3 text-blue-900">
                          Ý nghĩa các màu:
                        </h4>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                          <div className="flex items-center gap-3 bg-white p-3 rounded-lg">
                            <div className="w-6 h-6 border-2 border-green-500 bg-green-100 rounded"></div>
                            <div>
                              <div className="font-semibold text-green-700">
                                Khớp chính xác cao
                              </div>
                              <div className="text-gray-500 text-xs">
                                Vị trí và kích thước rất đúng (≥ 70%)
                              </div>
                            </div>
                          </div>
                          <div className="flex items-center gap-3 bg-white p-3 rounded-lg">
                            <div className="w-6 h-6 border-2 border-yellow-500 bg-yellow-100 rounded"></div>
                            <div>
                              <div className="font-semibold text-yellow-700">
                                Khớp khá tốt
                              </div>
                              <div className="text-gray-500 text-xs">
                                Vị trí và kích thước khá đúng (40-70%)
                              </div>
                            </div>
                          </div>
                          <div className="flex items-center gap-3 bg-white p-3 rounded-lg">
                            <div className="w-6 h-6 border-2 border-orange-500 bg-orange-100 rounded"></div>
                            <div>
                              <div className="font-semibold text-orange-700">
                                Cần điều chỉnh
                              </div>
                              <div className="text-gray-500 text-xs">
                                Vị trí hoặc kích thước chưa chính xác (&lt; 40%)
                              </div>
                            </div>
                          </div>
                          <div className="flex items-center gap-3 bg-white p-3 rounded-lg">
                            <div className="w-6 h-6 border-2 border-red-500 bg-red-100 border-dashed rounded"></div>
                            <div>
                              <div className="font-semibold text-red-700">
                                Thiếu trong code
                              </div>
                              <div className="text-gray-500 text-xs">
                                Phần tử trong thiết kế chưa được code
                              </div>
                            </div>
                          </div>
                          <div className="flex items-center gap-3 bg-white p-3 rounded-lg">
                            <div className="w-6 h-6 border-2 border-blue-500 bg-blue-100 rounded"></div>
                            <div>
                              <div className="font-semibold text-blue-700">
                                Thừa trong code
                              </div>
                              <div className="text-gray-500 text-xs">
                                Phần tử không có trong thiết kế gốc
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* Comprehensive Summary - Priority Issues */}
                {/* {layoutResult.comprehensive_summary && (
                  <div className="bg-white rounded-xl shadow-lg border p-6 mb-6">
                    <h3 className="text-2xl font-bold mb-4 text-gray-800 flex items-center gap-2">
                      <svg
                        className="w-8 h-8 text-indigo-600"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
                        />
                      </svg>
                      Tổng Hợp & Gợi Ý Cải Thiện
                    </h3>

                    <div
                      className={`p-6 rounded-lg mb-6 border-l-4 ${
                        layoutResult.comprehensive_summary.overall_color ===
                        "green"
                          ? "bg-green-50 border-green-500"
                          : layoutResult.comprehensive_summary.overall_color ===
                            "blue"
                          ? "bg-blue-50 border-blue-500"
                          : layoutResult.comprehensive_summary.overall_color ===
                            "yellow"
                          ? "bg-yellow-50 border-yellow-500"
                          : "bg-red-50 border-red-500"
                      }`}
                    >
                      <div className="flex items-start gap-4">
                        <div className="text-5xl">
                          {layoutResult.comprehensive_summary.overall_color ===
                          "green"
                            ? "🎉"
                            : layoutResult.comprehensive_summary
                                .overall_color === "blue"
                            ? "👍"
                            : layoutResult.comprehensive_summary
                                .overall_color === "yellow"
                            ? "⚠️"
                            : "🔧"}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center gap-3 mb-2">
                            <h4 className="text-2xl font-bold text-gray-800">
                              {layoutResult.comprehensive_summary.overall_grade}
                            </h4>
                            <span className="text-3xl font-black text-gray-700">
                              {(
                                layoutResult.comprehensive_summary
                                  .overall_score * 100
                              ).toFixed(0)}
                              %
                            </span>
                          </div>
                          <p className="text-gray-700 text-lg">
                            {layoutResult.comprehensive_summary.overall_message}
                          </p>
                        </div>
                      </div>
                    </div>

                    {layoutResult.comprehensive_summary.priority_issues &&
                      layoutResult.comprehensive_summary.priority_issues
                        .length > 0 && (
                        <div className="mb-6">
                          <h4 className="text-xl font-bold mb-3 text-gray-800">
                            Các vấn đề cần ưu tiên xử lý:
                          </h4>
                          <div className="space-y-3">
                            {layoutResult.comprehensive_summary.priority_issues.map(
                              (issue: any, idx: number) => (
                                <div
                                  key={idx}
                                  className={`p-4 rounded-lg border-l-4 ${
                                    issue.severity === "high"
                                      ? "bg-red-50 border-red-500"
                                      : issue.severity === "medium"
                                      ? "bg-yellow-50 border-yellow-500"
                                      : "bg-blue-50 border-blue-500"
                                  }`}
                                >
                                  <div className="flex items-start gap-3">
                                    <div className="text-2xl">
                                      {issue.severity === "high"
                                        ? "❗"
                                        : issue.severity === "medium"
                                        ? "⚠️"
                                        : "ℹ️"}
                                    </div>
                                    <div className="flex-1">
                                      <h5 className="font-bold text-gray-800 mb-1">
                                        {issue.title}
                                      </h5>
                                      <p className="text-gray-700 text-sm mb-2">
                                        {issue.description}
                                      </p>
                                      <p className="text-gray-600 text-sm italic">
                                        💡 {issue.suggestion}
                                      </p>
                                    </div>
                                  </div>
                                </div>
                              )
                            )}
                          </div>
                        </div>
                      )}

                    {layoutResult.comprehensive_summary.recommendations &&
                      layoutResult.comprehensive_summary.recommendations
                        .length > 0 && (
                        <div className="bg-gradient-to-r from-purple-50 to-indigo-50 p-5 rounded-lg border-2 border-purple-200">
                          <h4 className="text-lg font-bold mb-3 text-purple-900 flex items-center gap-2">
                            <svg
                              className="w-6 h-6"
                              fill="none"
                              stroke="currentColor"
                              viewBox="0 0 24 24"
                            >
                              <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                              />
                            </svg>
                            Gợi ý cải thiện:
                          </h4>
                          <ul className="space-y-2">
                            {layoutResult.comprehensive_summary.recommendations.map(
                              (rec: string, idx: number) => (
                                <li
                                  key={idx}
                                  className="flex items-start gap-2 text-purple-800"
                                >
                                  <span className="text-purple-600 font-bold">
                                    •
                                  </span>
                                  <span>{rec}</span>
                                </li>
                              )
                            )}
                          </ul>
                        </div>
                      )}
                  </div>
                )} */}

                {/* Text Issues Detail - với cropped screenshots */}
                {layoutResult.text_analysis &&
                  layoutResult.text_analysis.text_issues &&
                  layoutResult.text_analysis.text_issues.length > 0 && (
                    <div className="bg-white rounded-lg shadow border p-6 mb-6">
                      <h3 className="text-xl font-bold mb-4 text-gray-800 border-b pb-3">
                        Vấn Đề Về Văn Bản (
                        {layoutResult.text_analysis.total_issues})
                      </h3>

                      {/* Text Stats */}
                      <div className="bg-gray-50 p-4 rounded border mb-4">
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                          <div>
                            <div className="text-sm text-gray-600">
                              Độ chính xác văn bản
                            </div>
                            <div className="text-xl font-bold text-gray-800">
                              {layoutResult.text_analysis.text_accuracy_percentage.toFixed(
                                0
                              )}
                              %
                            </div>
                          </div>
                          <div>
                            <div className="text-sm text-gray-600">
                              Nghiêm trọng
                            </div>
                            <div className="text-xl font-bold text-gray-800">
                              {layoutResult.text_analysis.high_severity_count}
                            </div>
                          </div>
                          <div>
                            <div className="text-sm text-gray-600">
                              Trung bình
                            </div>
                            <div className="text-xl font-bold text-gray-800">
                              {layoutResult.text_analysis.medium_severity_count}
                            </div>
                          </div>
                          <div>
                            <div className="text-sm text-gray-600">Nhẹ</div>
                            <div className="text-xl font-bold text-gray-800">
                              {layoutResult.text_analysis.low_severity_count}
                            </div>
                          </div>
                        </div>
                      </div>

                      {/* Danh sách text issues với cropped screenshots */}
                      <div className="space-y-4">
                        {layoutResult.text_analysis.text_issues
                          .slice(0, visibleTextIssues)
                          .map((issue: any, idx: number) => (
                            <div
                              key={idx}
                              className="border rounded-lg p-4 bg-gray-50"
                            >
                              {/* Header với tên và severity */}
                              <div className="mb-4">
                                <span className="font-bold text-gray-800 text-lg">
                                  {issue.figma_element.name}
                                </span>
                                <span className="ml-2 text-xs px-2 py-1 rounded bg-gray-200 text-gray-700">
                                  {issue.html_element.tagName}
                                </span>
                                <span
                                  className={`ml-2 text-xs px-2 py-1 rounded font-medium ${
                                    issue.difference.severity === "high"
                                      ? "bg-red-100 text-red-700"
                                      : issue.difference.severity === "medium"
                                      ? "bg-yellow-100 text-yellow-700"
                                      : "bg-blue-100 text-blue-700"
                                  }`}
                                >
                                  {issue.difference.severity === "high"
                                    ? "Nghiêm trọng"
                                    : issue.difference.severity === "medium"
                                    ? "Trung bình"
                                    : "Nhẹ"}
                                </span>
                              </div>

                              {/* So sánh 2 ảnh: Figma vs HTML */}
                              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                                {/* Figma Screenshot */}
                                {issue.figma_cropped_screenshot && (
                                  <div>
                                    <div className="text-sm font-semibold text-gray-700 mb-2">
                                      Thiết kế Figma
                                    </div>
                                    <div className="border-2 border-green-500 rounded bg-white p-2">
                                      <img
                                        src={`data:image/png;base64,${issue.figma_cropped_screenshot}`}
                                        alt={`Figma design of ${issue.figma_element.name}`}
                                        className="w-full rounded"
                                        onError={(e) => {
                                          console.error(
                                            "Figma image load error:",
                                            e
                                          );
                                          e.currentTarget.style.display =
                                            "none";
                                        }}
                                      />
                                    </div>
                                  </div>
                                )}

                                {/* HTML Screenshot */}
                                {issue.cropped_screenshot && (
                                  <div>
                                    <div className="text-sm font-semibold text-gray-700 mb-2">
                                      Code HTML
                                    </div>
                                    <div className="border-2 border-red-500 rounded bg-white p-2">
                                      <img
                                        src={`data:image/png;base64,${issue.cropped_screenshot}`}
                                        alt={`HTML render of ${issue.figma_element.name}`}
                                        className="w-full rounded"
                                        onError={(e) => {
                                          console.error(
                                            "HTML image load error:",
                                            e
                                          );
                                          e.currentTarget.style.display =
                                            "none";
                                        }}
                                      />
                                    </div>
                                  </div>
                                )}
                              </div>

                              {/* Issue Description */}
                              <p className="text-sm text-gray-700 mb-3 font-medium">
                                {issue.difference.description}
                              </p>

                              {/* Text Comparison */}
                              {issue.difference.expected !== undefined && (
                                <div className="bg-white p-3 rounded border space-y-2 text-sm">
                                  <div>
                                    <span className="font-semibold text-gray-700">
                                      Thiết kế Figma:
                                    </span>
                                    <div className="mt-1 p-2 bg-green-50 border border-green-200 rounded">
                                      "{issue.difference.expected}"
                                    </div>
                                  </div>
                                  <div>
                                    <span className="font-semibold text-gray-700">
                                      Code HTML:
                                    </span>
                                    <div className="mt-1 p-2 bg-red-50 border border-red-200 rounded">
                                      "{issue.difference.actual}"
                                    </div>
                                  </div>
                                </div>
                              )}
                            </div>
                          ))}
                      </div>

                      {/* Nút xem thêm */}
                      {layoutResult.text_analysis.text_issues.length >
                        visibleTextIssues && (
                        <div className="mt-6 text-center">
                          <button
                            onClick={() =>
                              setVisibleTextIssues((prev) => prev + 10)
                            }
                            className="px-6 py-3 bg-blue-500 hover:bg-blue-600 text-white rounded-lg font-medium transition-colors shadow-md"
                          >
                            Xem thêm
                          </button>
                        </div>
                      )}
                    </div>
                  )}

                {/* Comprehensive Report Table - MAIN FEATURE */}

                {/* Detailed Stats - Collapsed by default */}
                {layoutResult.comprehensive_summary &&
                  layoutResult.comprehensive_summary.detailed_stats && (
                    <details className="bg-white rounded-xl shadow-lg border p-6">
                      <summary className="text-xl font-bold text-gray-800 cursor-pointer hover:text-indigo-600">
                        Thống kê chi tiết (Click để xem)
                      </summary>
                      <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-6">
                        {/* Layout Stats */}
                        <div>
                          <h4 className="font-bold text-lg mb-3 text-indigo-700">
                            Layout Statistics
                          </h4>
                          <div className="space-y-2 text-sm">
                            <div className="flex justify-between">
                              <span className="text-gray-600">
                                Figma Elements:
                              </span>
                              <span className="font-semibold">
                                {
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.layout.total_figma
                                }
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">
                                HTML Elements:
                              </span>
                              <span className="font-semibold">
                                {
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.layout.total_html
                                }
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">Matched:</span>
                              <span className="font-semibold text-green-600">
                                {
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.layout.matched
                                }
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">Precision:</span>
                              <span className="font-semibold">
                                {(
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.layout.precision * 100
                                ).toFixed(1)}
                                %
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">Recall:</span>
                              <span className="font-semibold">
                                {(
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.layout.recall * 100
                                ).toFixed(1)}
                                %
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">F1-Score:</span>
                              <span className="font-semibold">
                                {(
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.layout.f1_score * 100
                                ).toFixed(1)}
                                %
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">
                                Average IoU:
                              </span>
                              <span className="font-semibold">
                                {(
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.layout.average_iou * 100
                                ).toFixed(1)}
                                %
                              </span>
                            </div>
                          </div>
                        </div>

                        {/* Text Stats */}
                        <div>
                          <h4 className="font-bold text-lg mb-3 text-orange-700">
                            Text Statistics
                          </h4>
                          <div className="space-y-2 text-sm">
                            <div className="flex justify-between">
                              <span className="text-gray-600">
                                Total Issues:
                              </span>
                              <span className="font-semibold">
                                {
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.text.total_issues
                                }
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">
                                High Severity:
                              </span>
                              <span className="font-semibold text-red-600">
                                {
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.text.high_severity
                                }
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">
                                Medium Severity:
                              </span>
                              <span className="font-semibold text-yellow-600">
                                {
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.text.medium_severity
                                }
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">
                                Low Severity:
                              </span>
                              <span className="font-semibold text-blue-600">
                                {
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.text.low_severity
                                }
                              </span>
                            </div>
                            <div className="flex justify-between">
                              <span className="text-gray-600">
                                Text Accuracy:
                              </span>
                              <span className="font-semibold">
                                {
                                  layoutResult.comprehensive_summary
                                    .detailed_stats.text.accuracy_percentage
                                }
                                %
                              </span>
                            </div>
                          </div>
                        </div>
                      </div>
                    </details>
                  )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
  console.log(step);
  return (
    <>
      {step === "fetch"
        ? renderFetchStep()
        : step === "code"
        ? renderCodeStep()
        : renderCompareStep()}
    </>
  );
};

export default CodeEditor;
