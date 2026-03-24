from odoo.addons.web.controllers.export import ExcelExport
import json

class CustomExcelExport(ExcelExport):

    def from_data(self, fields, columns_headers, rows):
        json_index = next(
            (i for i, h in enumerate(columns_headers)
             if h.endswith('/Lc Amount Json') or h == 'Lc Amount Json'),
            None
        )
        if json_index is None:
            return super().from_data(fields, columns_headers, rows)
        json_columns = [
            ('total_foreign_currency', 'Total Foreign Currency'),
            ('currency_rates', 'Currency Rates'),
            ('total_amount', 'Total Amount'),
            ('paid_amount', 'Paid Amount'),
            ('currency_symbol', 'Currency Symbol'),
        ]
        base_header = columns_headers[json_index].rsplit('/', 1)[0] if '/' in columns_headers[json_index] else ''
        columns_headers.pop(json_index)
        for _, label in reversed(json_columns):
            header = f"{base_header}/{label}" if base_header else label
            columns_headers.insert(json_index, header)
        for row in rows:
            raw = row.pop(json_index)
            try:
                values = json.loads(raw or '{}')
            except Exception:
                values = {}
            for key, _ in reversed(json_columns):
                row.insert(json_index, values.get(key, ''))

        return super().from_data(fields, columns_headers, rows)
