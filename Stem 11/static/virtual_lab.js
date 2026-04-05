document.addEventListener('DOMContentLoaded', () => {
    const toggles = document.querySelectorAll('.nutrient-toggle');
    const leafBase = document.getElementById('leaf-base');
    const leafVeins = document.getElementById('leaf-veins');
    const leafSpots = document.getElementById('leaf-spots');
    const leafTips = document.getElementById('leaf-tips');
    const leafEdges = document.getElementById('leaf-edges');
    const leafChlorosis = document.getElementById('leaf-chlorosis');
    
    const educationContent = document.getElementById('education-content');
    const healthBar = document.getElementById('health-bar');
    const healthValue = document.getElementById('health-value');
    const resetBtn = document.getElementById('reset-btn');

    const nutrientData = {
        'N': {
            name: 'Nitơ (Nitrogen)',
            role: 'Thành phần của protein, axit nucleic, diệp lục.',
            symptoms: [
                'Cây bị còi cọc, chóp lá hóa vàng.',
                'Lá bắt đầu vàng từ lá già chuyển dần lên lá non.'
            ],
            penalty: 15
        },
        'P': {
            name: 'Photpho (Phosphorus)',
            role: 'Thành phần của axit nucleic, ATP, phospholipid.',
            symptoms: [
                'Lá nhỏ, màu lục đậm; thân, rễ kém phát triển.',
                'Đôi khi lá xuất hiện các vết màu đỏ hoặc tím.'
            ],
            penalty: 15
        },
        'K': {
            name: 'Kali (Potassium)',
            role: 'Hoạt hóa enzyme, cân bằng nước và ion, mở khí khổng.',
            symptoms: [
                'Lá màu vàng nhạt, mép lá màu đỏ.',
                'Mép lá bị cháy nâu và khô lại.'
            ],
            penalty: 12
        },
        'Mg': {
            name: 'Magie (Magnesium)',
            role: 'Thành phần trung tâm của diệp lục, hoạt hóa enzyme.',
            symptoms: [
                'Lá màu vàng; mép phiến lá màu cam, đỏ.',
                'Vàng giữa các gân lá (gân vẫn xanh).'
            ],
            penalty: 12
        },
        'Fe': {
            name: 'Sắt (Iron)',
            role: 'Cần thiết cho tổng hợp diệp lục, thành phần của cytochrome.',
            symptoms: [
                'Gân lá xanh, phiến lá vàng.',
                'Biểu hiện chủ yếu ở các lá non.'
            ],
            penalty: 10
        },
        'Mn': {
            name: 'Mangan (Manganese)',
            role: 'Hoạt hóa nhiều enzyme, tham gia quang phân ly nước.',
            symptoms: [
                'Lá có vết lớn đốm hoại tử dọc theo gân lá.',
                'Xuất hiện các đốm xám hoặc nâu.'
            ],
            penalty: 8
        },
        'B': {
            name: 'Bo (Boron)',
            role: 'Liên quan đến vận chuyển đường, phân chia tế bào.',
            symptoms: [
                'Vết đốm đen ở lá non và đỉnh sinh trưởng.',
                'Đỉnh sinh trưởng bị chết, lá bị biến dạng.'
            ],
            penalty: 8
        },
        'Zn': {
            name: 'Kẽm (Zinc)',
            role: 'Hoạt hóa enzyme, tham gia tổng hợp tryptophan.',
            symptoms: [
                'Lá có vết hoại tử.',
                'Lá nhỏ, biến dạng, các lóng thân ngắn lại.'
            ],
            penalty: 8
        },
        'Cu': {
            name: 'Đồng (Copper)',
            role: 'Thành phần của nhiều enzyme oxy hóa khử.',
            symptoms: [
                'Lá non màu lục đậm.',
                'Lá có thể bị biến dạng hoặc xoắn lại.'
            ],
            penalty: 7
        },
        'Mo': {
            name: 'Molypden (Molybdenum)',
            role: 'Thành phần của enzyme khử nitrate và cố định đạm.',
            symptoms: [
                'Cây còi cọc, lá màu lục nhạt.',
                'Lá có thể bị xoắn hoặc có đốm vàng.'
            ],
            penalty: 7
        },
        'S': {
            name: 'Lưu huỳnh (Sulfur)',
            role: 'Thành phần của axit amin (Cys, Met), vitamin.',
            symptoms: [
                'Lá hóa vàng, rễ kém phát triển.',
                'Triệu chứng giống thiếu Nitơ nhưng xuất hiện ở lá non trước.'
            ],
            penalty: 10
        },
        'Ca': {
            name: 'Canxi (Calcium)',
            role: 'Thành phần của thành tế bào, duy trì tính thấm màng.',
            symptoms: [
                'Lá nhỏ, mềm; chồi đỉnh bị chết.',
                'Rễ bị thối hoặc kém phát triển.'
            ],
            penalty: 12
        },
        'Cl': {
            name: 'Clo (Chlorine)',
            role: 'Tham gia quang phân ly nước, cân bằng ion.',
            symptoms: [
                'Lá nhỏ và hóa vàng.',
                'Đầu lá có thể bị héo.'
            ],
            penalty: 5
        }
    };

    let activeNutrients = new Set();

    function updateSimulation() {
        // Reset Visuals
        leafBase.classList.remove('leaf-n-deficient', 'leaf-p-deficient', 'leaf-s-mo-deficient');
        leafBase.style.fill = '';
        leafBase.style.filter = '';
        
        leafVeins.style.stroke = '';
        
        leafEdges.style.opacity = '0';
        leafEdges.style.stroke = 'none';

        leafChlorosis.style.opacity = '0';
        leafChlorosis.style.fill = 'none';

        leafSpots.classList.remove('leaf-spots-visible');
        leafTips.classList.remove('leaf-tips-dead');

        let totalPenalty = 0;
        
        activeNutrients.forEach(nutrient => {
            const data = nutrientData[nutrient];
            totalPenalty += data.penalty;

            switch(nutrient) {
                case 'N':
                    leafBase.classList.add('leaf-n-deficient');
                    break;
                case 'P':
                    leafBase.classList.add('leaf-p-deficient');
                    leafVeins.style.stroke = '#5b2c6f';
                    break;
                case 'K':
                    leafEdges.style.opacity = '1';
                    leafEdges.style.stroke = '#795548';
                    leafBase.style.fill = '#f4d03f'; // Yellowish tint for K
                    break;
                case 'Mg':
                    leafChlorosis.style.opacity = '0.6';
                    leafChlorosis.style.fill = '#f1c40f';
                    leafVeins.style.stroke = '#145a32';
                    break;
                case 'Fe':
                    leafBase.style.fill = '#f9e79f';
                    leafVeins.style.stroke = '#2ecc71'; // Green veins
                    break;
                case 'Mn':
                case 'Zn':
                    leafSpots.classList.add('leaf-spots-visible');
                    break;
                case 'B':
                case 'Ca':
                    leafTips.classList.add('leaf-tips-dead');
                    if (nutrient === 'Ca') leafBase.style.filter = 'saturate(0.5)';
                    break;
                case 'Cu':
                    leafBase.style.fill = '#0e6251'; // Darker blue-green
                    break;
                case 'Mo':
                case 'S':
                case 'Cl':
                    leafBase.classList.add('leaf-s-mo-deficient');
                    break;
            }
        });

        // Update Health Bar
        const currentHealth = Math.max(0, 100 - totalPenalty);
        healthBar.style.width = `${currentHealth}%`;
        healthValue.textContent = `${currentHealth}%`;
        
        if (currentHealth > 70) healthBar.style.background = '#00ff88';
        else if (currentHealth > 40) healthBar.style.background = '#f1c40f';
        else healthBar.style.background = '#ff4d4d';

        updateInfoPanel();
    }

    function updateInfoPanel() {
        if (activeNutrients.size === 0) {
            educationContent.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-microscope"></i>
                    <p>Chọn các chất để phân tích tình trạng thiếu hụt của cây.</p>
                </div>
            `;
            return;
        }

        let html = '';
        activeNutrients.forEach(nutrient => {
            const data = nutrientData[nutrient];
            html += `
                <div class="info-card glass-panel" style="margin-bottom: 15px; background: rgba(0,0,0,0.2); padding: 15px;">
                    <h3 style="font-size: 1.1rem; color: #00ff88;">${data.name}</h3>
                    <p style="font-size: 0.85rem; margin-bottom: 8px;"><strong>Vai trò:</strong> ${data.role}</p>
                    <p style="font-size: 0.85rem;"><strong>Dấu hiệu:</strong></p>
                    <ul style="font-size: 0.8rem; margin: 5px 0 0 15px;">
                        ${data.symptoms.map(s => `<li>${s}</li>`).join('')}
                    </ul>
                </div>
            `;
        });
        educationContent.innerHTML = html;
    }

    toggles.forEach(toggle => {
        toggle.addEventListener('change', (e) => {
            const nutrient = e.target.id.replace('toggle-', '');
            if (e.target.checked) activeNutrients.add(nutrient);
            else activeNutrients.delete(nutrient);
            updateSimulation();
        });
    });

    resetBtn.addEventListener('click', (e) => {
        e.preventDefault();
        activeNutrients.clear();
        toggles.forEach(t => t.checked = false);
        updateSimulation();
    });

    updateSimulation();
});
