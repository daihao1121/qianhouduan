import { API_BASE_URL, apiClient } from "./client";

export async function detectForgery(imageFile, onUploadProgress) {
  let uploadProgressHandler = onUploadProgress;
  let options = {};

  if (onUploadProgress && typeof onUploadProgress === "object") {
    options = onUploadProgress;
    uploadProgressHandler = options.onUploadProgress;
  }

  if (arguments.length >= 3 && arguments[2] && typeof arguments[2] === "object") {
    options = arguments[2];
  }

  const formData = new FormData();
  formData.append("image", imageFile);
  if (options.params && typeof options.params === "object") {
    formData.append("params_json", JSON.stringify(options.params));
  }

  const response = await apiClient.post("/detect", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: typeof uploadProgressHandler === "function" ? uploadProgressHandler : undefined,
    signal: options.signal,
  });

  return response.data;
}

export function toAbsoluteUrl(url) {
  if (!url) return "";
  if (/^https?:\/\//i.test(url)) return url;
  return `${API_BASE_URL}/${url.replace(/^\//, "")}`;
}
