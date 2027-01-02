from typing import List, Optional

import numpy as np
import pandas as pd

from defeatbeta_api.data.finance_item import FinanceItem
from defeatbeta_api.data.finance_value import FinanceValue
from defeatbeta_api.data.statement import Statement
from defeatbeta_api.data.statement_visitor import StatementVisitor
from defeatbeta_api.utils.util import load_item_dictionary


class PrintVisitor(StatementVisitor):
    def __init__(self, labels=None):
        self.finance_item_describe = load_item_dictionary() if labels is None else labels
        self.table_data = []
        self.headers = []
        self.parent_index = []
        self.frame_rows = []
        self.row_meta = []

    def visit_title(self, fields: List[str]) -> None:
        self.headers = fields

    def visit_row(self,
                  parent_item: Optional[FinanceItem],
                  item: FinanceItem,
                  values: Optional[List[FinanceValue]],
                  layer: int,
                  has_children: bool) -> None:
        if values is None or (parent_item is not None and parent_item not in self.parent_index):
            return

        prefix = " " * layer + ("+" if has_children else "")
        item_desc = self.finance_item_describe.get(item.label_key or item.title, item.title)

        row_data = [prefix + item_desc]
        frame = [item_desc]

        for v in values:
            if v is None:
                row_data.append("*")
                frame.append("*")
            else:
                report_value = v.get_report_value()
                if report_value is None:
                    row_data.append("*")
                    frame.append("*")
                else:
                    if -1000 <= report_value <= 1000:
                        row_data.append(str(report_value))
                        frame.append(report_value)
                    else:
                        row_data.append(f"{report_value // 1000:,}")
                        frame.append(report_value)
        if has_children:
            self.parent_index.append(item)
        self.table_data.append(row_data)
        self.frame_rows.append(frame)
        self.row_meta.append({"indent": layer, "is_section": has_children})

    def get_statement(self) -> Statement:
        statement = Statement(self._get_data(), self._get_table_string(), self.row_meta)
        return statement

    def _get_data(self) -> pd.DataFrame:
        """Build the frame once, with the dtypes and index of row-by-row .loc appends."""
        if not self.frame_rows:
            return pd.DataFrame(columns=self.headers)
        # Appends inferred dtypes from the first row and widened a column once it received
        # a reported value; pandas versions differ in how. Let the installed pandas infer them
        # from the first row plus one row holding each column's first later value, if any.
        sample = pd.DataFrame(columns=self.headers)
        sample.loc[0] = self.frame_rows[0]
        rest = self.frame_rows[1:]
        if rest:
            sample.loc[1] = [next((row[i] for row in rest if not isinstance(row[i], str)), rest[0][i])
                             for i in range(len(self.headers))]
        data = pd.DataFrame(self.frame_rows, columns=self.headers, dtype=object,
                            index=pd.Index(np.arange(len(self.frame_rows), dtype="int64")))
        return data.astype(sample.dtypes.to_dict())

    def _get_table_string(self) -> str:
        col_widths = [
            max(len(str(cell)) for cell in col)
            for col in zip(*self.table_data, self.headers)
        ]

        separator = "|-" + "-+-".join("-" * w for w in col_widths) + "-|"
        lines = [separator]

        header = "| " + " | ".join(f"{h:^{w}}" for h, w in zip(self.headers, col_widths)) + " |"
        lines.append(header)
        lines.append(separator)

        for row in self.table_data:
            line = "| " + " | ".join(f"{str(cell):<{w}}" for cell, w in zip(row, col_widths)) + " |"
            lines.append(line)

        lines.append(separator)
        return "\n".join(lines)
