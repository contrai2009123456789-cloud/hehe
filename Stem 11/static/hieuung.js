document.addEventListener("DOMContentLoaded", function(){

    const buttons = document.querySelectorAll("#danhgia button");

    buttons.forEach(btn => {
        btn.addEventListener("click", function(e){

            e.preventDefault();

            const value = this.value;
            console.log("Value gửi:", value); // 👈 debug

            fetch("/feedback", {
                method: "POST",
                headers: {
                    "Content-Type": "application/x-www-form-urlencoded"
                },
                body: `danh-gia=${encodeURIComponent(value)}`
            })
            .then(res => res.json())
            .then(data => {
                document.getElementById("loicamon").style.display = "block";
            });

        });
    });

});