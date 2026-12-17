document.addEventListener('DOMContentLoaded', () => {
    // UI Elements
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const dropzoneContent = document.getElementById('dropzoneContent');
    const previewContainer = document.getElementById('previewContainer');
    const imagePreview = document.getElementById('imagePreview');
    const btnRemoveImage = document.getElementById('btnRemoveImage');
    const fileNameDisplay = document.getElementById('fileNameDisplay');

    const confSlider = document.getElementById('confSlider');
    const confValueDisplay = document.getElementById('confValueDisplay');
    const effnetConfSlider = document.getElementById('effnetConfSlider');
    const effnetConfValueDisplay = document.getElementById('effnetConfValueDisplay');
    const btnAnalyze = document.getElementById('btnAnalyze');
    const spinner = document.getElementById('spinner');

    const emptyState = document.getElementById('emptyState');
    const resultsContainer = document.getElementById('resultsContainer');

    const metricTotalBeans = document.getElementById('metricTotalBeans');
    const metricDefectTypes = document.getElementById('metricDefectTypes');
    const metricAvgConfidence = document.getElementById('metricAvgConfidence');

    const annotatedImage = document.getElementById('annotatedImage');
    const originalImage = document.getElementById('originalImage');
    const classSummaryTags = document.getElementById('classSummaryTags');
    const detectionsTableBody = document.getElementById('detectionsTableBody');

    const tabBtns = document.querySelectorAll('.tab-btn');

    let selectedFile = null;

    // Confidence Sliders Update
    confSlider.addEventListener('input', (e) => {
        confValueDisplay.textContent = `${e.target.value}%`;
    });

    if (effnetConfSlider) {
        effnetConfSlider.addEventListener('input', (e) => {
            effnetConfValueDisplay.textContent = `${e.target.value}%`;
        });
    }

    // File Input Selection
    fileInput.addEventListener('change', (e) => {
        if (e.target.files && e.target.files[0]) {
            handleFileSelect(e.target.files[0]);
        }
    });

    // Drag & Drop Events
    ['dragenter', 'dragover'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.add('dragover');
        });
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.remove('dragover');
        });
    });

    dropzone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        if (dt.files && dt.files[0]) {
            handleFileSelect(dt.files[0]);
        }
    });

    function handleFileSelect(file) {
        if (!file.type.startsWith('image/')) {
            alert('Please select a valid image file (JPG, PNG, WEBP, etc.)');
            return;
        }

        selectedFile = file;
        fileNameDisplay.innerHTML = `<i class="fa-solid fa-file-image"></i> ${file.name}`;

        // Invalidate previous analysis
        clearCurrentAnalysis();
        emptyState.classList.remove('hidden');
        resultsContainer.classList.add('hidden');

        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            dropzoneContent.classList.add('hidden');
            previewContainer.classList.remove('hidden');
            btnAnalyze.disabled = false;
        };
        reader.readAsDataURL(file);
    }

    // Remove Selected Image
    btnRemoveImage.addEventListener('click', (e) => {
        e.stopPropagation();
        resetFileInput();
    });

    function resetFileInput() {
        selectedFile = null;
        fileInput.value = '';
        imagePreview.src = '';
        dropzoneContent.classList.remove('hidden');
        previewContainer.classList.add('hidden');
        btnAnalyze.disabled = true;

        clearCurrentAnalysis();
        emptyState.classList.remove('hidden');
        resultsContainer.classList.add('hidden');
        sessionStorage.removeItem('coffeeAnalysis');
        const btnViewDashboard = document.getElementById('btnViewDashboard');
        if (btnViewDashboard) btnViewDashboard.classList.add('hidden');
    }

    // Tab Switching
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            const targetId = btn.dataset.target;
            document.querySelectorAll('.view-pane').forEach(pane => {
                pane.classList.remove('active');
            });
            document.getElementById(targetId).classList.add('active');
        });
    });

    let currentDetections = [];
    let currentSampleName = '';
    let currentOriginalImageUrl = '';
    let chartInstance = null;
    let availableClasses = [
        'BLACK', 'BROKEN', 'BROWN', 'BigBroken',
        'IMMATURE', 'INSECT', 'MIXED', 'MOLD', 'PartlyBlack'
    ];
    let correctionHistory = [];
    let activeCorrectionDetection = null;
    const gradcamCache = new Map();

    const metricConfirmed = document.getElementById('metricConfirmed');
    const metricUncertain = document.getElementById('metricUncertain');
    const metricProcessingTime = document.getElementById('metricProcessingTime');

    const infoYoloThresh = document.getElementById('infoYoloThresh');
    const infoEffnetThresh = document.getElementById('infoEffnetThresh');
    const infoSampleName = document.getElementById('infoSampleName');

    const tableSearchInput = document.getElementById('tableSearchInput');
    const tableStatusFilter = document.getElementById('tableStatusFilter');
    const tableSortSelect = document.getElementById('tableSortSelect');
    const btnResetFilters = document.getElementById('btnResetFilters');
    const btnExportCsv = document.getElementById('btnExportCsv');

    // Grad-CAM DOM elements
    const gradcamSection = document.getElementById('gradcamSection');
    const gradcamBeanSelect = document.getElementById('gradcamBeanSelect');
    const gradcamPredClass = document.getElementById('gradcamPredClass');
    const gradcamConfScore = document.getElementById('gradcamConfScore');
    const gradcamTargetLayer = document.getElementById('gradcamTargetLayer');
    const gradcamStatusText = document.getElementById('gradcamStatusText');
    const gradcamCropImg = document.getElementById('gradcamCropImg');
    const gradcamOverlayImg = document.getElementById('gradcamOverlayImg');

    // Correction Modal & History DOM elements
    const correctionHistoryTableBody = document.getElementById('correctionHistoryTableBody');
    const btnExportHistoryCsv = document.getElementById('btnExportHistoryCsv');
    const correctionModal = document.getElementById('correctionModal');
    const btnCloseCorrectionModal = document.getElementById('btnCloseCorrectionModal');
    const btnCancelCorrection = document.getElementById('btnCancelCorrection');
    const btnSaveCorrection = document.getElementById('btnSaveCorrection');
    const corrBeanId = document.getElementById('corrBeanId');
    const corrOriginalClass = document.getElementById('corrOriginalClass');
    const corrConfidence = document.getElementById('corrConfidence');
    const correctionClassSelect = document.getElementById('correctionClassSelect');
    const correctionNoteInput = document.getElementById('correctionNoteInput');

    function escapeHtml(str) {
        return String(str ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function csvCell(val) {
        const s = String(val ?? '');
        return `"${s.replace(/"/g, '""')}"`;
    }

    function getLatestCorrectionForBean(imageUrl, beanId) {
        if (!imageUrl || beanId === undefined || beanId === null) return null;
        return correctionHistory.find(
            c => c.image_url === imageUrl && Number(c.bean_id) === Number(beanId)
        ) || null;
    }

    async function fetchCorrectionHistory() {
        try {
            const resp = await fetch('/api/corrections');
            if (!resp.ok) return;
            const payload = await resp.json();
            correctionHistory = Array.isArray(payload.corrections) ? payload.corrections : [];
            renderCorrectionHistory();
            if (currentDetections.length > 0) {
                renderFilteredTable();
            }
        } catch (e) {
            console.warn('Could not load correction history:', e);
        }
    }

    function renderCorrectionHistory() {
        if (!correctionHistoryTableBody) return;
        if (!correctionHistory || correctionHistory.length === 0) {
            correctionHistoryTableBody.innerHTML = `
                    <tr>
                        <td colspan="7" style="text-align:center; color: var(--text-muted); padding: 1rem;">
                            No manual corrections recorded yet.
                        </td>
                    </tr>
                `;
            return;
        }

        correctionHistoryTableBody.innerHTML = correctionHistory.map(item => {
            const confPct = `${(Number(item.confidence_score || 0) * 100).toFixed(1)}%`;
            const ts = item.timestamp ? new Date(item.timestamp).toLocaleString() : '--';
            return `
                    <tr>
                        <td style="white-space:nowrap; font-size:0.72rem; color:var(--text-secondary);">${escapeHtml(ts)}</td>
                        <td style="font-size:0.75rem;">${escapeHtml(item.sample_name || 'Unknown')}</td>
                        <td><strong>#${escapeHtml(item.bean_id ?? '--')}</strong></td>
                        <td><span class="class-badge">${escapeHtml(item.original_predicted_class)}</span></td>
                        <td><span class="class-badge" style="border-color:var(--uncertain-border); color:var(--uncertain-color); background:var(--uncertain-bg);">${escapeHtml(item.corrected_class)}</span></td>
                        <td>${escapeHtml(confPct)}</td>
                        <td><span class="status-badge status-uncertain">${escapeHtml(item.review_status)}</span></td>
                    </tr>
                `;
        }).join('');
    }

    function populateGradCamSelector(detections) {
        if (!gradcamBeanSelect) return;
        gradcamBeanSelect.innerHTML = '';
        if (!detections || detections.length === 0) {
            if (gradcamSection) gradcamSection.classList.add('hidden');
            return;
        }
        if (gradcamSection) gradcamSection.classList.remove('hidden');

        detections.forEach(det => {
            const opt = document.createElement('option');
            opt.value = String(det.id);
            const confPct = det.confidence_percent || `${Math.round((det.effnet_confidence || 0) * 100)}%`;
            opt.textContent = `Bean #${det.id} — ${det.class} (${confPct})`;
            gradcamBeanSelect.appendChild(opt);
        });
    }

    async function loadGradCamForBean(det, scrollIntoView = false) {
        if (!det || !currentOriginalImageUrl) return;
        if (gradcamBeanSelect) {
            gradcamBeanSelect.value = String(det.id);
        }
        if (scrollIntoView && gradcamSection) {
            gradcamSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }

        const cacheKey = `${currentOriginalImageUrl}|${det.id}`;
        if (gradcamCache.has(cacheKey)) {
            displayGradCamResult(gradcamCache.get(cacheKey), det);
            return;
        }

        if (gradcamPredClass) gradcamPredClass.textContent = det.class || '--';
        if (gradcamConfScore) gradcamConfScore.textContent = det.confidence_percent || '--';
        if (gradcamStatusText) gradcamStatusText.textContent = `Generating Grad-CAM for Bean #${det.id}...`;

        try {
            const resp = await fetch('/api/gradcam', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    image_url: currentOriginalImageUrl,
                    bbox: det.bbox,
                    target_class: det.effnet_class || det.class,
                    bean_id: det.id
                })
            });
            const payload = await resp.json();
            if (!resp.ok || !payload.success) {
                throw new Error(payload.error || 'Grad-CAM request failed');
            }
            gradcamCache.set(cacheKey, payload);
            displayGradCamResult(payload, det);
        } catch (err) {
            if (gradcamStatusText) {
                gradcamStatusText.textContent = `Grad-CAM unavailable: ${err.message}`;
            }
        }
    }

    function displayGradCamResult(payload, det) {
        if (gradcamCropImg) gradcamCropImg.src = payload.crop_image || '';
        if (gradcamOverlayImg) gradcamOverlayImg.src = payload.gradcam_overlay || '';
        if (gradcamPredClass) gradcamPredClass.textContent = det.class || payload.predicted_class || '--';
        if (gradcamConfScore) {
            gradcamConfScore.textContent = det.confidence_percent || payload.confidence_percent || '--';
        }
        if (gradcamTargetLayer) gradcamTargetLayer.textContent = payload.target_layer || 'features[-1]';
        if (gradcamStatusText) {
            gradcamStatusText.textContent = `Bean #${det.id} (${payload.crop_width}×${payload.crop_height}px crop)`;
        }
    }

    function openCorrectionModal(det) {
        if (!det || !correctionModal) return;
        activeCorrectionDetection = det;

        const existing = getLatestCorrectionForBean(currentOriginalImageUrl, det.id);
        const origClass = det.effnet_class || det.class || '';
        const confPct = det.confidence_percent || `${Math.round((det.effnet_confidence || 0) * 100)}%`;

        if (corrBeanId) corrBeanId.textContent = `#${det.id}`;
        if (corrOriginalClass) corrOriginalClass.textContent = det.class || origClass;
        if (corrConfidence) corrConfidence.textContent = confPct;

        if (correctionClassSelect) {
            correctionClassSelect.innerHTML = availableClasses.map(cls =>
                `<option value="${escapeHtml(cls)}">${escapeHtml(cls)}</option>`
            ).join('');
            const preselect = existing ? existing.corrected_class : origClass;
            if (availableClasses.includes(preselect)) {
                correctionClassSelect.value = preselect;
            }
        }
        if (correctionNoteInput) {
            correctionNoteInput.value = existing && existing.notes ? existing.notes : '';
        }
        correctionModal.classList.remove('hidden');
    }

    function closeCorrectionModal() {
        if (correctionModal) correctionModal.classList.add('hidden');
        activeCorrectionDetection = null;
    }

    async function saveManualCorrection() {
        if (!activeCorrectionDetection || !correctionClassSelect) return;
        const det = activeCorrectionDetection;
        const correctedClass = correctionClassSelect.value;
        const origClass = det.effnet_class || det.class || '';
        const confScore = det.effnet_confidence !== undefined ? det.effnet_confidence : (det.confidence || 0);
        const sampleLabel = selectedFile ? selectedFile.name : (currentSampleName || 'Sample');

        if (btnSaveCorrection) btnSaveCorrection.disabled = true;
        try {
            const resp = await fetch('/api/corrections', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    sample_name: sampleLabel,
                    image_url: currentOriginalImageUrl,
                    bean_id: det.id,
                    bbox: det.bbox,
                    original_predicted_class: origClass,
                    corrected_class: correctedClass,
                    confidence_score: confScore,
                    yolo_confidence: det.yolo_confidence,
                    is_uncertain: Boolean(det.is_uncertain),
                    notes: correctionNoteInput ? correctionNoteInput.value.trim() : ''
                })
            });
            const payload = await resp.json();
            if (!resp.ok || !payload.success) {
                throw new Error(payload.error || 'Failed to save correction');
            }
            correctionHistory.unshift(payload.correction);
            renderCorrectionHistory();
            renderFilteredTable();
            closeCorrectionModal();
        } catch (err) {
            alert(`Correction Error: ${err.message}`);
        } finally {
            if (btnSaveCorrection) btnSaveCorrection.disabled = false;
        }
    }

    // Reset file selection clear current detections
    function clearCurrentAnalysis() {
        currentDetections = [];
        currentOriginalImageUrl = '';
        gradcamCache.clear();
        if (gradcamCropImg) gradcamCropImg.src = '';
        if (gradcamOverlayImg) gradcamOverlayImg.src = '';
        if (gradcamBeanSelect) gradcamBeanSelect.innerHTML = '';
        if (chartInstance) {
            chartInstance.destroy();
            chartInstance = null;
        }
    }

    // Analyze Image API Call
    btnAnalyze.addEventListener('click', async () => {
        if (!selectedFile) return;

        setLoadingState(true);
        const startTime = performance.now();

        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('confidence', (confSlider.value / 100).toString());
        if (effnetConfSlider) {
            formData.append('effnet_confidence', (effnetConfSlider.value / 100).toString());
        }

        try {
            const response = await fetch('/predict', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.error || 'Failed to complete analysis');
            }

            const elapsedMs = Math.round(performance.now() - startTime);
            const data = await response.json();
            renderResults(data, elapsedMs);

        } catch (err) {
            alert(`Analysis Error: ${err.message}`);
        } finally {
            setLoadingState(false);
        }
    });

    function setLoadingState(isLoading) {
        btnAnalyze.disabled = isLoading;
        if (isLoading) {
            btnAnalyze.querySelector('.btn-text').classList.add('hidden');
            spinner.classList.remove('hidden');
        } else {
            btnAnalyze.querySelector('.btn-text').classList.remove('hidden');
            spinner.classList.add('hidden');
        }
    }

    // Render Detection Results
    function renderResults(data, elapsedMs) {
        emptyState.classList.add('hidden');
        resultsContainer.classList.remove('hidden');

        currentDetections = data.detections || [];
        currentOriginalImageUrl = data.original_image_url || '';
        if (Array.isArray(data.available_classes) && data.available_classes.length > 0) {
            availableClasses = data.available_classes;
        }

        // 1. Four Compact Stat Cards
        const totalCount = data.total_detections || 0;
        const uncertainCount = currentDetections.filter(d => d.is_uncertain === true).length;
        const confirmedCount = totalCount - uncertainCount;

        metricTotalBeans.textContent = totalCount;
        if (metricConfirmed) metricConfirmed.textContent = confirmedCount;
        if (metricUncertain) metricUncertain.textContent = uncertainCount;
        if (metricProcessingTime) {
            metricProcessingTime.textContent = elapsedMs >= 1000 ? `${(elapsedMs / 1000).toFixed(2)}s` : `${elapsedMs} ms`;
        }

        // 2. Hybrid Model Info Panel Values
        if (infoYoloThresh) infoYoloThresh.textContent = `${confSlider.value}%`;
        if (infoEffnetThresh && effnetConfSlider) infoEffnetThresh.textContent = `${effnetConfSlider.value}%`;
        if (infoSampleName) infoSampleName.textContent = selectedFile ? selectedFile.name : (currentSampleName || 'Unknown');

        // 3. Images
        annotatedImage.src = `${data.annotated_image_url}?t=${Date.now()}`;
        originalImage.src = `${data.original_image_url}?t=${Date.now()}`;

        // 3b. Explainable AI (Grad-CAM) for detected crops
        populateGradCamSelector(currentDetections);
        if (currentDetections.length > 0 && currentOriginalImageUrl) {
            loadGradCamForBean(currentDetections[0], false);
        }

        // 4. Render Predicted-Class Distribution Chart (Chart.js)
        // 4. Render Batch Inspection Analytics
        renderBatchAnalytics(data);

        // 5. Render Predicted-Class Distribution Chart (Chart.js)
        renderDistributionChart(currentDetections);

        // 5. Class Summary Badges
        renderSummaryBadges(data.class_counts);

        // 6. Reset filters and populate table
        resetTableFilters();
        renderFilteredTable();

        // 7. Save to sessionStorage for Analysis Dashboard page
        try {
            sessionStorage.setItem('coffeeAnalysis', JSON.stringify({
                data: data,
                elapsedMs: elapsedMs,
                yoloThresh: confSlider ? confSlider.value : '25',
                effnetThresh: effnetConfSlider ? effnetConfSlider.value : '50',
                sampleName: selectedFile ? selectedFile.name : 'Sample'
            }));
        } catch (e) {
            console.warn('Could not save to sessionStorage:', e);
        }

        // 8. Show View Dashboard button
        const btnViewDashboard = document.getElementById('btnViewDashboard');
        if (btnViewDashboard) {
            btnViewDashboard.classList.remove('hidden');
        }
    }

    // Batch Inspection Analytics Rendering
    function renderBatchAnalytics(data) {
        const elDetected = document.getElementById('batchDetectedCount');
        const elClassified = document.getElementById('batchClassifiedCount');
        const elDefective = document.getElementById('batchDefectiveCount');
        const elNonDefective = document.getElementById('batchNonDefectiveCount');
        const elDefectPct = document.getElementById('batchDefectPct');
        const elTopDefect = document.getElementById('batchTopDefect');
        const elSummary = document.getElementById('batchSummaryText');

        if (!elDetected || !elSummary) return;

        const detections = (data && Array.isArray(data.detections)) ? data.detections : [];
        const detectedCount = detections.length;

        const classified = detections.filter(d =>
            d && typeof d.class === 'string' && d.class.trim() !== '' && d.class.trim().toLowerCase() !== 'unknown'
        );
        const classifiedCount = classified.length;

        // All 9 classes in DEFAULT_CLASSES are defect categories (no non-defective class in model).
        const defectiveCount = classifiedCount;
        const defectPct = classifiedCount > 0
            ? `${((defectiveCount / classifiedCount) * 100).toFixed(1)}%`
            : '0.0%';

        const counts = {};
        for (const det of classified) {
            const cls = det.class.trim();
            counts[cls] = (counts[cls] || 0) + 1;
        }

        const sortedClasses = Object.entries(counts).sort((a, b) => b[1] - a[1]);
        const topDefectText = sortedClasses.length > 0
            ? `${sortedClasses[0][0]} (${sortedClasses[0][1]})`
            : 'None';

        elDetected.textContent = detectedCount;
        if (elClassified) elClassified.textContent = classifiedCount;
        if (elDefective) elDefective.textContent = defectiveCount;
        if (elNonDefective) elNonDefective.textContent = 'N/A';
        if (elDefectPct) elDefectPct.textContent = defectPct;
        if (elTopDefect) elTopDefect.textContent = topDefectText;

        if (detectedCount === 0) {
            elSummary.innerHTML = 'No coffee beans were detected in this image. Try lowering the YOLO11 detection confidence threshold.';
            return;
        }

        if (classifiedCount === 0) {
            elSummary.innerHTML = `Detected <strong>${detectedCount}</strong> bean(s), but none were successfully classified.`;
            return;
        }

        const distList = sortedClasses.map(([cls, cnt]) => `${escapeHtml(cls)}: <strong>${cnt}</strong>`).join(' &bull; ');
        elSummary.innerHTML = `
                <div><strong>Classified Beans:</strong> ${classifiedCount} of ${detectedCount} detected &nbsp;|&nbsp; <strong>Defect Rate:</strong> ${defectPct} &nbsp;|&nbsp; <strong>Most Common:</strong> ${escapeHtml(topDefectText)}</div>
                <div style="margin-top: 6px;"><strong>Distribution:</strong> ${distList}</div>
                <div class="batch-summary-note">Note: All 9 model classes represent defect categories; no validated grading standard is applied.</div>
            `;
    }

    // Distribution Chart Rendering
    function renderDistributionChart(detections) {
        const chartCanvas = document.getElementById('distributionChart');
        if (!chartCanvas) return;

        if (chartInstance) {
            chartInstance.destroy();
            chartInstance = null;
        }

        // Count per class, separating confirmed and uncertain consistently
        const classMap = {};
        detections.forEach(det => {
            const cls = det.effnet_class || det.class;
            if (!classMap[cls]) {
                classMap[cls] = { confirmed: 0, uncertain: 0 };
            }
            if (det.is_uncertain) {
                classMap[cls].uncertain += 1;
            } else {
                classMap[cls].confirmed += 1;
            }
        });

        const labels = Object.keys(classMap);
        const confirmedData = labels.map(l => classMap[l].confirmed);
        const uncertainData = labels.map(l => classMap[l].uncertain);

        const ctx = chartCanvas.getContext('2d');
        chartInstance = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels.length > 0 ? labels : ['No Detections'],
                datasets: [
                    {
                        label: 'Confirmed',
                        data: labels.length > 0 ? confirmedData : [0],
                        backgroundColor: '#E7BD35',
                        borderColor: '#E7BD35',
                        borderWidth: 1,
                        borderRadius: 4
                    },
                    {
                        label: 'Uncertain',
                        data: labels.length > 0 ? uncertainData : [0],
                        backgroundColor: '#A8B0BC',
                        borderColor: '#A8B0BC',
                        borderWidth: 1,
                        borderRadius: 4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: '#B8A495',
                            font: { family: 'Outfit', size: 11 }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            footer: (items) => {
                                let sum = 0;
                                items.forEach(i => sum += i.raw);
                                return `Total for class: ${sum}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        stacked: true,
                        ticks: { color: '#B8A495', font: { family: 'Outfit', size: 10 } },
                        grid: { color: 'rgba(212, 163, 115, 0.08)' }
                    },
                    y: {
                        stacked: true,
                        beginAtZero: true,
                        ticks: { color: '#B8A495', precision: 0, font: { family: 'Outfit', size: 10 } },
                        grid: { color: 'rgba(212, 163, 115, 0.08)' }
                    }
                }
            }
        });
    }

    // Summary Badges
    function renderSummaryBadges(classCounts) {
        classSummaryTags.innerHTML = '';
        if (classCounts && Object.keys(classCounts).length > 0) {
            for (const [cls, count] of Object.entries(classCounts)) {
                const badge = document.createElement('div');
                const isUncertain = cls.startsWith('Uncertain');
                badge.className = `badge ${isUncertain ? 'badge-uncertain' : ''}`;
                if (isUncertain) {
                    badge.style.background = 'rgba(230, 126, 34, 0.15)';
                    badge.style.borderColor = 'rgba(230, 126, 34, 0.4)';
                    badge.style.color = '#e67e22';
                }
                badge.innerHTML = `
                        <span>${cls}</span>
                        <span class="badge-count">${count}</span>
                    `;
                classSummaryTags.appendChild(badge);
            }
        } else {
            classSummaryTags.innerHTML = '<span class="text-muted" style="font-size:0.85rem">No defect classes detected</span>';
        }
    }

    // Table Filtering & Sorting
    function getFilteredDetections() {
        let list = [...currentDetections];

        // Search filter: Strictly matches predicted class name (e.g. 'black' matches 'BLACK' and 'Uncertain (BLACK)')
        const searchVal = (tableSearchInput ? tableSearchInput.value : '').trim().toLowerCase();
        if (searchVal) {
            list = list.filter(d => {
                const predClass = (d.effnet_class || '').toLowerCase();
                const fullLabel = (d.class || '').toLowerCase();
                // Matches if search term matches the predicted class name or the display label
                return predClass.includes(searchVal) || fullLabel.includes(searchVal);
            });
        }

        // Status filter
        const statusVal = tableStatusFilter ? tableStatusFilter.value : 'all';
        if (statusVal === 'confirmed') {
            list = list.filter(d => !d.is_uncertain);
        } else if (statusVal === 'uncertain') {
            list = list.filter(d => d.is_uncertain === true);
        }

        // Sort
        const sortVal = tableSortSelect ? tableSortSelect.value : 'id_asc';
        list.sort((a, b) => {
            if (sortVal === 'id_asc') {
                return (a.id || 0) - (b.id || 0);
            } else if (sortVal === 'conf_desc') {
                const cA = a.effnet_confidence !== undefined ? a.effnet_confidence : a.confidence;
                const cB = b.effnet_confidence !== undefined ? b.effnet_confidence : b.confidence;
                return cB - cA;
            } else if (sortVal === 'conf_asc') {
                const cA = a.effnet_confidence !== undefined ? a.effnet_confidence : a.confidence;
                const cB = b.effnet_confidence !== undefined ? b.effnet_confidence : b.confidence;
                return cA - cB;
            } else if (sortVal === 'yolo_desc') {
                return (b.yolo_confidence || 0) - (a.yolo_confidence || 0);
            }
            return 0;
        });

        return list;
    }

    function renderFilteredTable() {
        detectionsTableBody.innerHTML = '';
        const filtered = getFilteredDetections();

        if (filtered.length > 0) {
            filtered.forEach(det => {
                const row = document.createElement('tr');
                const bboxStr = (det.bbox && det.bbox.length === 4)
                    ? `[${det.bbox.map(n => Math.round(n)).join(', ')}]`
                    : 'N/A';
                const effnetPct = det.confidence_percent || `${Math.round((det.effnet_confidence || 0) * 100)}%`;
                const yoloPct = det.yolo_confidence !== undefined ? `${Math.round(det.yolo_confidence * 100)}%` : 'N/A';
                const isUncertain = det.is_uncertain === true;

                const statusBadge = isUncertain
                    ? `<span class="status-badge status-uncertain"><i class="fa-solid fa-circle-question"></i> Uncertain</span>`
                    : `<span class="status-badge status-confirmed"><i class="fa-solid fa-circle-check"></i> Confirmed</span>`;

                const userCorr = getLatestCorrectionForBean(currentOriginalImageUrl, det.id);
                const corrHint = userCorr
                    ? `<div><span class="correction-pill" title="Pending expert validation"><i class="fa-solid fa-user-pen"></i> Corrected: ${escapeHtml(userCorr.corrected_class)}</span></div>`
                    : '';

                row.innerHTML = `
                        <td><strong>${det.id}</strong></td>
                        <td>
                            <span class="class-badge">${escapeHtml(det.class)}</span>
                            ${corrHint}
                        </td>
                        <td><strong>${effnetPct}</strong></td>
                        <td><span>${yoloPct}</span></td>
                        <td>${statusBadge}</td>
                        <td class="bbox-cell">${bboxStr}</td>
                        <td class="table-actions-cell">
                            <button type="button" class="btn-table-action btn-gradcam" data-bean-id="${det.id}" title="View Grad-CAM heatmap">
                                <i class="fa-solid fa-fire"></i> Grad-CAM
                            </button>
                            <button type="button" class="btn-table-action btn-correct" data-bean-id="${det.id}" title="Manually correct defect class">
                                <i class="fa-solid fa-pen-to-square"></i> Correct
                            </button>
                        </td>
                    `;

                const btnGradcam = row.querySelector('.btn-gradcam');
                if (btnGradcam) {
                    btnGradcam.addEventListener('click', () => loadGradCamForBean(det, true));
                }
                const btnCorrect = row.querySelector('.btn-correct');
                if (btnCorrect) {
                    btnCorrect.addEventListener('click', () => openCorrectionModal(det));
                }
                detectionsTableBody.appendChild(row);
            });
        } else {
            detectionsTableBody.innerHTML = `
                    <tr>
                        <td colspan="7" style="text-align:center; color: var(--text-muted); padding: 2rem;">
                            <i class="fa-solid fa-filter-circle-xmark" style="font-size:1.5rem; display:block; margin-bottom:0.5rem; color:var(--text-muted);"></i>
                            No matching detections found for the selected filter or search criteria.
                        </td>
                    </tr>
                `;
        }
    }

    function resetTableFilters() {
        if (tableSearchInput) tableSearchInput.value = '';
        if (tableStatusFilter) tableStatusFilter.value = 'all';
        if (tableSortSelect) tableSortSelect.value = 'id_asc';
    }

    // Table Filter Event Listeners
    if (tableSearchInput) tableSearchInput.addEventListener('input', renderFilteredTable);
    if (tableStatusFilter) tableStatusFilter.addEventListener('change', renderFilteredTable);
    if (tableSortSelect) tableSortSelect.addEventListener('change', renderFilteredTable);
    if (btnResetFilters) {
        btnResetFilters.addEventListener('click', () => {
            resetTableFilters();
            renderFilteredTable();
        });
    }

    // Feature 3: Export CSV Button (Separate 9 Columns)
    if (btnExportCsv) {
        btnExportCsv.addEventListener('click', () => {
            if (!currentDetections || currentDetections.length === 0) {
                alert('No detections available to export. Run an analysis first.');
                return;
            }

            const headers = [
                'Detection ID',
                'Predicted Class',
                'Classifier Confidence',
                'YOLO Confidence',
                'Status',
                'x1',
                'y1',
                'x2',
                'y2',
                'Review Status',
                'Corrected Class',
                'Correction Timestamp'
            ];

            const rows = currentDetections.map(d => {
                const id = d.id;
                const pClass = csvCell(d.class || '');
                const effConf = d.effnet_confidence !== undefined ? Number(d.effnet_confidence).toFixed(4) : Number(d.confidence || 0).toFixed(4);
                const yoloConf = d.yolo_confidence !== undefined ? Number(d.yolo_confidence).toFixed(4) : '';
                const status = d.is_uncertain ? 'Uncertain' : 'Confirmed';
                const bbox = d.bbox || [0, 0, 0, 0];
                const x1 = bbox[0] !== undefined ? bbox[0] : '';
                const y1 = bbox[1] !== undefined ? bbox[1] : '';
                const x2 = bbox[2] !== undefined ? bbox[2] : '';
                const y2 = bbox[3] !== undefined ? bbox[3] : '';
                const corr = getLatestCorrectionForBean(currentOriginalImageUrl, d.id);
                const revStatus = csvCell(corr ? corr.review_status : 'Unreviewed');
                const corrClass = csvCell(corr ? corr.corrected_class : '');
                const corrTime = csvCell(corr ? corr.timestamp : '');

                return [id, pClass, effConf, yoloConf, status, x1, y1, x2, y2, revStatus, corrClass, corrTime].join(',');
            });

            const csvContent = [headers.join(','), ...rows].join('\r\n');
            const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
            const blobUrl = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.setAttribute('href', blobUrl);
            const sampleBase = selectedFile ? selectedFile.name : (currentSampleName || 'sample');
            const cleanSampleName = sampleBase.replace(/\.[^/.]+$/, '').replace(/[^a-zA-Z0-9_-]/g, '_');
            link.setAttribute('download', `coffee_defect_analysis_${cleanSampleName}.csv`);
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            URL.revokeObjectURL(blobUrl);
        });
    }

    // Grad-CAM & Correction Event Listeners
    if (gradcamBeanSelect) {
        gradcamBeanSelect.addEventListener('change', (e) => {
            const selectedId = Number(e.target.value);
            const det = currentDetections.find(d => Number(d.id) === selectedId);
            if (det) loadGradCamForBean(det, false);
        });
    }
    if (btnCloseCorrectionModal) btnCloseCorrectionModal.addEventListener('click', closeCorrectionModal);
    if (btnCancelCorrection) btnCancelCorrection.addEventListener('click', closeCorrectionModal);
    if (btnSaveCorrection) btnSaveCorrection.addEventListener('click', saveManualCorrection);
    if (correctionModal) {
        correctionModal.addEventListener('click', (e) => {
            if (e.target === correctionModal) closeCorrectionModal();
        });
    }
    if (btnExportHistoryCsv) {
        btnExportHistoryCsv.addEventListener('click', () => {
            if (!correctionHistory || correctionHistory.length === 0) {
                alert('No correction history available to export.');
                return;
            }
            const headers = [
                'Correction ID', 'Timestamp', 'Sample Name', 'Bean ID',
                'Original Predicted Class', 'Corrected Class', 'Confidence Score',
                'Review Status', 'Verified Ground Truth', 'Notes'
            ];
            const rows = correctionHistory.map(c => [
                csvCell(c.correction_id),
                csvCell(c.timestamp),
                csvCell(c.sample_name),
                c.bean_id ?? '',
                csvCell(c.original_predicted_class),
                csvCell(c.corrected_class),
                Number(c.confidence_score || 0).toFixed(4),
                csvCell(c.review_status),
                c.verified_ground_truth ? 'True' : 'False',
                csvCell(c.notes || '')
            ].join(','));

            const csvContent = [headers.join(','), ...rows].join('\r\n');
            const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
            const blobUrl = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.setAttribute('href', blobUrl);
            link.setAttribute('download', 'coffee_correction_history.csv');
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            URL.revokeObjectURL(blobUrl);
        });
    }

    // Load persisted correction history on startup
    fetchCorrectionHistory();

    // 9. Restore State from sessionStorage if returning to Inspection page
    try {
        const savedRaw = sessionStorage.getItem('coffeeAnalysis');
        if (savedRaw) {
            const saved = JSON.parse(savedRaw);
            if (saved && saved.data) {
                if (confSlider && saved.yoloThresh) {
                    confSlider.value = saved.yoloThresh;
                    confValueDisplay.textContent = `${saved.yoloThresh}%`;
                }
                if (effnetConfSlider && saved.effnetThresh) {
                    effnetConfSlider.value = saved.effnetThresh;
                    effnetConfValueDisplay.textContent = `${saved.effnetThresh}%`;
                }
                if (saved.sampleName) {
                    currentSampleName = saved.sampleName;
                    if (fileNameDisplay) {
                        fileNameDisplay.innerHTML = `<i class="fa-solid fa-file-image"></i> ${saved.sampleName}`;
                    }
                }
                renderResults(saved.data, saved.elapsedMs || 0);
                // Also preview original image if available
                if (saved.data.original_image_url && imagePreview) {
                    imagePreview.src = `${saved.data.original_image_url}?t=${Date.now()}`;
                    dropzoneContent.classList.add('hidden');
                    previewContainer.classList.remove('hidden');
                }
            }
        }
    } catch (e) {
        console.warn('Could not restore analysis state:', e);
    }
});
