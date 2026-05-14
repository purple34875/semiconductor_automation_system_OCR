const FIELD_ORDER = [
  "number",
  "cassette_id",
  "process_id",
  "operator_id",
  "work_date",
  "start_time",
  "end_time",
  "remarks",
];

const STATUS_LABELS = {
  normal: "정상",
  corrected: "자동 보정",
  needs_review: "검토 필요",
  invalid: "형식 오류",
  empty_allowed: "공란 허용",
};

let currentAnalyzeResponse = null;

const imageInput = document.getElementById("imageInput");
const analyzeButton = document.getElementById("analyzeButton");
const confirmButton = document.getElementById("confirmButton");
const previewImage = document.getElementById("previewImage");
const statusMessage = document.getElementById("statusMessage");
const summaryBox = document.getElementById("summaryBox");
const reviewList = document.getElementById("reviewList");
const resultTableBody = document.getElementById("resultTableBody");

imageInput.addEventListener("change", () => {
  const file = imageInput.files?.[0];
  if (!file) {
    previewImage.removeAttribute("src");
    return;
  }
  previewImage.src = URL.createObjectURL(file);
  statusMessage.textContent = `${file.name} 선택됨`;
});

analyzeButton.addEventListener("click", async () => {
  const file = imageInput.files?.[0];
  if (!file) {
    statusMessage.textContent = "먼저 이미지를 선택해주세요.";
    return;
  }

  const formData = new FormData();
  formData.append("file", file);

  statusMessage.textContent = "OCR 분석 중입니다. 잠시만 기다려주세요.";
  analyzeButton.disabled = true;
  confirmButton.disabled = true;

  try {
    const response = await fetch("/ocr/analyze", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.detail || "OCR 분석에 실패했습니다.");
    }

    currentAnalyzeResponse = payload;
    renderAnalyzeResult(payload);
    statusMessage.textContent = "OCR 분석이 완료되었습니다. 결과를 검토한 뒤 저장할 수 있습니다.";
    confirmButton.disabled = false;
  } catch (error) {
    statusMessage.textContent = error.message;
  } finally {
    analyzeButton.disabled = false;
  }
});

confirmButton.addEventListener("click", async () => {
  if (!currentAnalyzeResponse) {
    statusMessage.textContent = "저장할 OCR 결과가 없습니다.";
    return;
  }

  const rows = collectTableRows();
  confirmButton.disabled = true;
  statusMessage.textContent = "저장 전 검증 및 DB 저장을 진행 중입니다.";

  try {
    const response = await fetch("/ocr/confirm", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        run_id: currentAnalyzeResponse.run_id,
        rows,
      }),
    });
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.detail || "DB 저장 중 오류가 발생했습니다.");
    }

    if (payload.success) {
      statusMessage.textContent = payload.message;
    } else {
      statusMessage.textContent = payload.message;
      renderValidationErrors(payload.errors || []);
    }
  } catch (error) {
    statusMessage.textContent = error.message;
  } finally {
    confirmButton.disabled = false;
  }
});

function renderAnalyzeResult(payload) {
  document.getElementById("originalImage").src = payload.images.original;
  document.getElementById("tableImage").src = payload.images.table_cropped;
  document.getElementById("bboxImage").src = payload.images.bbox_overlay;
  document.getElementById("recognitionImage").src = payload.images.recognition_overlay;

  summaryBox.classList.remove("empty");
  summaryBox.innerHTML = `
    <strong>총 ${payload.summary.total_rows}행 / ${payload.summary.total_cells}셀</strong><br>
    정상 ${payload.summary.normal_cells}셀<br>
    자동 보정 ${payload.summary.corrected_cells}셀<br>
    검토 필요 ${payload.summary.needs_review_cells}셀<br>
    형식 오류 ${payload.summary.invalid_cells}셀
  `;

  renderReviewList(payload.rows);
  renderResultTable(payload.rows);
}

function renderReviewList(rows) {
  const reviewCells = [];
  rows.forEach((row) => {
    row.cells.forEach((cell) => {
      if (cell.status === "needs_review" || cell.status === "invalid") {
        reviewCells.push(cell);
      }
    });
  });

  reviewList.innerHTML = "";
  if (reviewCells.length === 0) {
    const div = document.createElement("div");
    div.className = "review-item";
    div.textContent = "현재 검토 필요 항목이 없습니다.";
    reviewList.appendChild(div);
    return;
  }

  reviewCells.slice(0, 12).forEach((cell) => {
    const div = document.createElement("div");
    div.className = "review-item";
    div.textContent = `행 ${cell.row_index} / ${cell.field_name}: ${cell.raw_text || "(빈 값)"}${cell.reason ? ` - ${cell.reason}` : ""}`;
    reviewList.appendChild(div);
  });
}

function renderResultTable(rows) {
  resultTableBody.innerHTML = "";

  rows.forEach((row) => {
    const tr = document.createElement("tr");
    tr.dataset.rowIndex = String(row.row_index);

    tr.appendChild(createTextCell(row.row_index));
    tr.appendChild(createStatusCell(row.status));

    const cellMap = {};
    row.cells.forEach((cell) => {
      cellMap[cell.field_name] = cell;
    });

    FIELD_ORDER.forEach((fieldName) => {
      const cell = cellMap[fieldName] || {};
      const td = document.createElement("td");
      const status = cell.status || "normal";
      td.className = `cell-${status}`;

      const input = document.createElement("input");
      input.value = row.data[fieldName] || "";
      input.dataset.fieldName = fieldName;
      td.appendChild(input);

      if (cell.reason || cell.confidence !== undefined) {
        const note = document.createElement("small");
        note.className = "cell-note";
        const parts = [];
        if (cell.confidence !== undefined) {
          parts.push(`conf=${Number(cell.confidence).toFixed(3)}`);
        }
        if (cell.reason) {
          parts.push(cell.reason);
        }
        note.textContent = parts.join(" | ");
        td.appendChild(note);
      }

      tr.appendChild(td);
    });

    resultTableBody.appendChild(tr);
  });
}

function createTextCell(text) {
  const td = document.createElement("td");
  td.textContent = text;
  return td;
}

function createStatusCell(status) {
  const td = document.createElement("td");
  td.className = "row-status";
  td.textContent = STATUS_LABELS[status] || status;
  return td;
}

function collectTableRows() {
  const rows = [];
  resultTableBody.querySelectorAll("tr").forEach((tr) => {
    const rowIndex = Number(tr.dataset.rowIndex);
    if (!rowIndex) {
      return;
    }

    const data = {};
    tr.querySelectorAll("input").forEach((input) => {
      data[input.dataset.fieldName] = input.value;
    });

    rows.push({
      row_index: rowIndex,
      data,
    });
  });
  return rows;
}

function renderValidationErrors(errors) {
  reviewList.innerHTML = "";
  if (!errors.length) {
    return;
  }

  errors.forEach((error) => {
    const div = document.createElement("div");
    div.className = "review-item";
    div.textContent = `행 ${error.row_index} / ${error.field_name}: ${error.value} - ${error.reason}`;
    reviewList.appendChild(div);
  });
}
