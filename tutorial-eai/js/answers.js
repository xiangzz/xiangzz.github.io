(function () {
    function upgrade() {
        var boxes = document.querySelectorAll('.answer-section');
        Array.prototype.forEach.call(boxes, function (box) {
            var details = document.createElement('details');
            details.className = 'answer-toggle';
            var summary = document.createElement('summary');
            summary.textContent = '查看参考答案（先自己做一遍）';
            details.appendChild(summary);
            var body = document.createElement('div');
            body.className = 'answer-body';
            while (box.firstChild) body.appendChild(box.firstChild);
            details.appendChild(body);
            box.parentNode.replaceChild(details, box);
        });
    }
    window.addEventListener('beforeprint', function () {
        Array.prototype.forEach.call(document.querySelectorAll('details.answer-toggle'), function (d) {
            d.open = true;
        });
    });
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', upgrade);
    else upgrade();
})();
