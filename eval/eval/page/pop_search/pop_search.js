frappe.pages['pop-search'].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'POP search',
		single_column: true
	});
	$(page.main).html(`
		<div style="padding:20px" class ="pop">
			<h1>Search the PO Processer</h1>
			<br>
			<hr>
			<input type="text" id="input" placeholder="Scan the PO"></input>
			<br>
			<br>
			<button class="btn primary-btn" id="button"> SCAN </button>
			<hr>
			<h2>POP DATA</h2>
			<hr>
			<table id="res" style="width: 100%; border-collapse: collapse;margin: 20px 0;border: solid">
				<thead>
					<th >POP ID</th>
					<th >Created By</th>
					<th >Created On</th>
				</thead>
			</table>
			<div id="err"></div>
		</div>
		`);
	$("#button").click(async () => {
		let code = $("#input").val()
		if (code.length === 0) {
			await new frappe.ui.Scanner({
				dialog: true,
				multiple: false,
				on_scan(data) {
					let newcode = data.decodedText;
					frappe.call({
						method: "eval.api.get_pop",
						args: {
							barcode: newcode,
						},
						callback(r) {
							if (r.message != "Invalid Code") {
								console.log("hi")
								let table = document.getElementById("res");
								const tbody = table.createTBody();
								const row = tbody.insertRow();
								const cell1 = row.insertCell(0);
								cell1.textContent = r.message.name;
								const cell2 = row.insertCell(1);
								cell2.textContent = r.message.owner;
								const cell3 = row.insertCell(2);
								cell3.textContent = r.message.creation;
							}
							else {
								let err = document.getElementById("err")
								let msg = document.createElement("h3")
								msg.textContent = r.message
								err.append(msg)
							}
						}
					});
				}
			});

		}
		else {
			frappe.call({
				method: "eval.api.get_pop",
				args: {
					barcode: code,
				},
				callback(r) {
					if (r.message != "Invalid Code") {
						console.log("hi")
						let table = document.getElementById("res");
						const tbody = table.createTBody();
						const row = tbody.insertRow();
						const cell1 = row.insertCell(0);
						cell1.textContent = r.message.name;
						const cell2 = row.insertCell(1);
						cell2.textContent = r.message.owner;
						const cell3 = row.insertCell(2);
						cell3.textContent = r.message.creation;
					}
					else {
						let err = document.getElementById("err")
						let msg = document.createElement("h3")
						msg.textContent = r.message
						err.append(msg)
					}
				}
			});
		}
	}

	);
}