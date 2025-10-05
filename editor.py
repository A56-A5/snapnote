import sys
from PyQt5.QtWidgets import (
    QMainWindow,
    QToolBar,
    QAction,
    QGraphicsView,
    QGraphicsScene,
    QApplication,
    QFileDialog,
    QMessageBox,
    QRubberBand,
)
from PyQt5.QtGui import (
    QIcon,
    QPixmap,
    QPainterPath,
    QPen,
    QColor,
    QImage,
    QTransform,
    QFont,
    QKeySequence,
)
from PyQt5.QtCore import Qt, QPointF, QRectF
from PyQt5.QtWidgets import QColorDialog, QInputDialog, QFontDialog, QToolButton, QMenu
import urllib.request


class CanvasView(QGraphicsView):
    def __init__(self, scene: QGraphicsScene, editor: 'EditorWindow'):
        super().__init__(scene)
        self.editor = editor
        self._active_path_item = None
        self._current_path = None
        self.setDragMode(QGraphicsView.RubberBandDrag)
        # Crop rubber band
        self._rubber_band = QRubberBand(QRubberBand.Rectangle, self)
        self._rubber_origin = None
        # Drag and drop support
        self.setAcceptDrops(True)

    def mousePressEvent(self, event):
        if self.editor.current_tool == 'draw' and event.button() == Qt.LeftButton:
            scene_pos = self.mapToScene(event.pos())
            self._current_path = QPainterPath(scene_pos)
            pen = QPen(self.editor.pen_color)
            pen.setWidth(self.editor.pen_width)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            self._active_path_item = self.scene().addPath(self._current_path, pen)
            self._active_path_item.setZValue(self.editor._Z_DRAWING)
            event.accept()
            return
        if self.editor.current_tool == 'text' and event.button() == Qt.LeftButton:
            scene_pos = self.mapToScene(event.pos())
            self.editor._place_text_item(scene_pos)
            event.accept()
            return
        if self.editor.current_tool == 'crop' and event.button() == Qt.LeftButton:
            self._rubber_origin = event.pos()
            self._rubber_band.setGeometry(QRectF(self._rubber_origin, self._rubber_origin).toRect())
            self._rubber_band.show()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.editor.current_tool == 'draw' and self._current_path is not None:
            scene_pos = self.mapToScene(event.pos())
            self._current_path.lineTo(scene_pos)
            # Update the graphics item path incrementally for smooth drawing
            self._active_path_item.setPath(self._current_path)
            event.accept()
            return
        if self.editor.current_tool == 'crop' and self._rubber_origin is not None:
            rect = QRectF(self._rubber_origin, event.pos()).normalized().toRect()
            self._rubber_band.setGeometry(rect)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.editor.current_tool == 'draw' and event.button() == Qt.LeftButton:
            self._current_path = None
            self._active_path_item = None
            # Snapshot after a stroke completes
            self.editor._snapshot_scene()
            event.accept()
            return
        if self.editor.current_tool == 'crop' and event.button() == Qt.LeftButton:
            self._rubber_band.hide()
            rect = QRectF(self._rubber_origin, event.pos()).normalized()
            self._rubber_origin = None
            # Map viewport rect to scene
            scene_rect = QRectF(self.mapToScene(rect.topLeft().toPoint()), self.mapToScene(rect.bottomRight().toPoint())).normalized()
            self.editor._apply_crop(scene_rect)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def dragEnterEvent(self, event):
        md = event.mimeData()
        if md.hasImage() or md.hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event):
        md = event.mimeData()
        if md.hasImage():
            image = md.imageData()
            pm = QPixmap.fromImage(image)
            self.editor._insert_pixmap(pm)
            event.acceptProposedAction()
            return
        if md.hasUrls():
            for url in md.urls():
                local = url.toLocalFile()
                if local:
                    pm = QPixmap(local)
                    if not pm.isNull():
                        self.editor._insert_pixmap(pm)
                        event.acceptProposedAction()
                        return
        super().dropEvent(event)


class EditorWindow(QMainWindow):
    def __init__(self, pixmap: QPixmap, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SnapNote Editor")
        self.resize(max(600, pixmap.width() + 200), max(400, pixmap.height() + 150))

        # Graphics scene/view for image editing canvas
        self.scene = QGraphicsScene(self)
        self.view = CanvasView(self.scene, self)
        self.view.setRenderHints(self.view.renderHints())
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.setAlignment(Qt.AlignCenter)
        self.setCentralWidget(self.view)

        # Connect selection changes to update transform handles
        self.scene.selectionChanged.connect(self._on_selection_changed)

        # Z-order constants
        self._Z_BASE = 0
        self._Z_OVERLAY = 10
        self._Z_DRAWING = 1000
        self._Z_TEXT = 2000
        self._Z_OUTLINE = 20000
        self._Z_HANDLES = 21000

        # Add the base image to the scene
        self._base_pixmap_item = self.scene.addPixmap(pixmap)
        self._base_pixmap_item.setFlag(self._base_pixmap_item.ItemIsSelectable, False)
        self._base_pixmap_item.setFlag(self._base_pixmap_item.ItemIsMovable, False)
        self._base_pixmap_item.setZValue(self._Z_BASE)
        self._canvas_outline = None
        self._update_canvas_outline()
        # Transform mode for selected images
        self._transform_mode = False

        # Tool state
        self.current_tool = None  # one of: None, 'draw', 'text', 'crop'
        self.pen_color = QColor(255, 0, 0)
        self.pen_width = 3
        self.text_color = QColor(0, 0, 0)
        self.text_font = QFont()

        # Basic toolbar scaffold (tools to be implemented in next tasks)
        self._icons = self._load_icons()
        self._build_toolbar()

        # Shortcuts
        self._install_shortcuts()

        # Undo/redo history as scene snapshots
        self._history = []  # list[QImage]
        self._history_index = -1
        self._snapshot_scene(clear_forward=False)

    def load_pixmap(self, pixmap: QPixmap) -> None:
        self._reset_scene_with_pixmap(pixmap)
        self._history.clear()
        self._history_index = -1
        self._snapshot_scene(clear_forward=False)
        # Reposition outline/handles on any scene change
        try:
            self.scene.changed.disconnect()
        except Exception:
            pass
        self.scene.changed.connect(self._on_scene_changed)

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Tools", self)
        toolbar.setIconSize(toolbar.iconSize())
        self.addToolBar(Qt.TopToolBarArea, toolbar)

        # Draw tool (toggle)
        self.draw_action = QAction(self._icons.get('draw', QIcon()), "Draw", self)
        self.draw_action.setToolTip("Freehand draw")
        self.draw_action.setCheckable(True)
        self.draw_action.triggered.connect(self._toggle_draw_tool)

        self.text_action = QAction(self._icons.get('text', QIcon()), "Text", self)
        self.text_action.setToolTip("Add text")
        self.text_action.setCheckable(True)
        self.text_action.triggered.connect(self._toggle_text_tool)

        insert_img_action = QAction(self._icons.get('image', QIcon()), "Insert Image", self)
        insert_img_action.setToolTip("Insert image")
        insert_img_action.triggered.connect(self._insert_image)

        self.crop_action = QAction(self._icons.get('crop', QIcon()), "Crop", self)
        self.crop_action.setToolTip("Crop")
        self.crop_action.setCheckable(True)
        self.crop_action.triggered.connect(self._toggle_crop_tool)

        transform_action = QAction(self._icons.get('resize', QIcon()), "Transform Selected", self)
        transform_action.setCheckable(True)
        transform_action.triggered.connect(self._toggle_transform_mode)


        # Minimal view helpers
        zoom_in_action = QAction(self._icons.get('zoom_in', QIcon()), "Zoom In", self)
        zoom_in_action.setToolTip("Zoom in")
        zoom_in_action.triggered.connect(lambda: self.view.scale(1.1, 1.1))

        zoom_out_action = QAction(self._icons.get('zoom_out', QIcon()), "Zoom Out", self)
        zoom_out_action.setToolTip("Zoom out")
        zoom_out_action.triggered.connect(lambda: self.view.scale(1/1.1, 1/1.1))

        # Save / Copy actions
        save_action = QAction(self._icons.get('save', QIcon()), "Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._save_to_file)

        copy_action = QAction(self._icons.get('copy', QIcon()), "Copy", self)
        copy_action.setShortcut("Ctrl+C")
        copy_action.triggered.connect(self._copy_to_clipboard)

        # Draw settings dropdown
        draw_menu = QMenu(self)
        pen_color_action = QAction(self._icons.get('color', QIcon()), "Pen Color", self)
        pen_color_action.triggered.connect(self._choose_pen_color)
        pen_width_action = QAction(self._icons.get('width', QIcon()), "Pen Width", self)
        pen_width_action.triggered.connect(self._choose_pen_width)
        draw_menu.addAction(pen_color_action)
        draw_menu.addAction(pen_width_action)
        draw_btn = QToolButton(self)
        draw_btn.setDefaultAction(self.draw_action)
        draw_btn.setPopupMode(QToolButton.MenuButtonPopup)
        draw_btn.setMenu(draw_menu)

        # Text settings dropdown
        text_menu = QMenu(self)
        text_color_action = QAction(self._icons.get('text_color', QIcon()), "Text Color", self)
        text_color_action.triggered.connect(self._choose_text_color)
        text_font_action = QAction(self._icons.get('text_font', QIcon()), "Text Font", self)
        text_font_action.triggered.connect(self._choose_text_font)
        text_menu.addAction(text_color_action)
        text_menu.addAction(text_font_action)
        text_btn = QToolButton(self)
        text_btn.setDefaultAction(self.text_action)
        text_btn.setPopupMode(QToolButton.MenuButtonPopup)
        text_btn.setMenu(text_menu)

        # Undo / Redo
        undo_action = QAction(self._icons.get('undo', QIcon()), "Undo", self)
        undo_action.setShortcut("Ctrl+Shift+Z")
        undo_action.triggered.connect(self._undo)
        redo_action = QAction(self._icons.get('redo', QIcon()), "Redo", self)
        redo_action.setShortcut("Ctrl+Y")
        redo_action.triggered.connect(self._redo)

        # Z-order controls (simplified to front/back only for clarity)
        bring_front_action = QAction(self._icons.get('bring_front', QIcon()), "Bring To Front", self)
        bring_front_action.triggered.connect(self._bring_to_front)
        send_back_action = QAction(self._icons.get('send_back', QIcon()), "Send To Back", self)
        send_back_action.triggered.connect(self._send_to_back)

        toolbar.addAction(zoom_in_action)
        toolbar.addAction(zoom_out_action)
        toolbar.addSeparator()
        # Use buttons with dropdowns; add each widget once
        toolbar.addWidget(draw_btn)
        toolbar.addWidget(text_btn)
        toolbar.addAction(insert_img_action)
        toolbar.addAction(self.crop_action)
        toolbar.addAction(transform_action)
        toolbar.addSeparator()
        toolbar.addAction(bring_front_action)
        toolbar.addAction(send_back_action)
        toolbar.addSeparator()
        toolbar.addAction(undo_action)
        toolbar.addAction(redo_action)
        toolbar.addSeparator()
        toolbar.addAction(save_action)
        toolbar.addAction(copy_action)

    def _install_shortcuts(self) -> None:
        # QActions already have shortcuts; handle Escape here
        pass

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.Paste):
            self._paste_from_clipboard()
            event.accept()
            return
        if event.key() == Qt.Key_Escape:
            # Cancel current tool
            if self.current_tool == 'draw':
                self.draw_action.setChecked(False)
                self.current_tool = None
                event.accept()
                return
            if self.current_tool == 'text':
                self.text_action.setChecked(False)
                self.current_tool = None
                event.accept()
                return
            if self.current_tool == 'crop':
                self.crop_action.setChecked(False)
                self.current_tool = None
                event.accept()
                return
            if self.current_tool == 'transform':
                # Find the transform action and uncheck it
                for action in self.findChildren(QAction):
                    if hasattr(action, 'text') and action.text() == "Transform Selected":
                        action.setChecked(False)
                        break
                self.current_tool = None
                self._transform_mode = False
                self._update_transform_handles()
                event.accept()
                return
        super().keyPressEvent(event)

    def _toggle_draw_tool(self, checked: bool) -> None:
        self.current_tool = 'draw' if checked else None
        if checked:
            self.text_action.setChecked(False)
            self.crop_action.setChecked(False)
            # Clear transform mode
            self._transform_mode = False
            self._update_transform_handles()

    def _toggle_text_tool(self, checked: bool) -> None:
        self.current_tool = 'text' if checked else None
        if checked:
            self.draw_action.setChecked(False)
            self.crop_action.setChecked(False)
            # Clear transform mode
            self._transform_mode = False
            self._update_transform_handles()

    def _toggle_crop_tool(self, checked: bool) -> None:
        self.current_tool = 'crop' if checked else None
        if checked:
            self.draw_action.setChecked(False)
            self.text_action.setChecked(False)
            # Clear transform mode
            self._transform_mode = False
            self._update_transform_handles()

    def _target_rect(self) -> QRectF:
        # Always return only the canvas (base pixmap) size for copy/save
        return self._base_pixmap_item.sceneBoundingRect()

    def _render_to_image(self) -> QImage:
        target_rect = self._target_rect()
        img = QImage(int(target_rect.width()), int(target_rect.height()), QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        painter_origin = target_rect.topLeft()
        painter = None
        try:
            from PyQt5.QtGui import QPainter
            painter = QPainter(img)
            painter.translate(-painter_origin)
            self.scene.render(painter, target=QRectF(img.rect()), source=target_rect)
        finally:
            if painter is not None:
                painter.end()
        return img

    def _save_to_file(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(self, "Save Image", "snap.png", "PNG Files (*.png);;JPEG Files (*.jpg *.jpeg)")
        if not filename:
            return
        img = self._render_to_image()
        if not img.save(filename):
            QMessageBox.warning(self, "Save Failed", "Could not save image to file.")

    def _copy_to_clipboard(self) -> None:
        img = self._render_to_image()
        QApplication.clipboard().setImage(img)

    # ----- Icons -----
    def _load_icons(self) -> dict:
        # Simple in-memory loader from URLs
        urls = {
            'draw': 'https://img.icons8.com/ios-filled/50/000000/pencil-tip.png',
            'text': 'https://img.icons8.com/ios-filled/50/000000/text.png',
            'image': 'https://img.icons8.com/ios-filled/50/000000/add-image.png',
            'crop': 'https://img.icons8.com/ios-filled/50/000000/crop.png',
            'resize': 'https://img.icons8.com/ios-filled/50/000000/resize.png',
            'zoom_in': 'https://img.icons8.com/ios-filled/50/000000/zoom-in.png',
            'zoom_out': 'https://img.icons8.com/ios-filled/50/000000/zoom-out.png',
            'save': 'https://img.icons8.com/ios-filled/50/000000/save--v1.png',
            'copy': 'https://img.icons8.com/ios-filled/50/000000/copy.png',
            'color': 'https://img.icons8.com/ios-filled/50/000000/paint-palette.png',
            'width': 'https://img.icons8.com/ios-filled/50/000000/resize-four-directions.png',
            'text_color': 'https://img.icons8.com/ios-filled/50/000000/font-color.png',
            'text_font': 'https://img.icons8.com/ios-filled/50/000000/font.png',
            'undo': 'https://img.icons8.com/ios-filled/50/000000/undo.png',
            'redo': 'https://img.icons8.com/ios-filled/50/000000/redo.png',
            'bring_front': 'https://img.icons8.com/ios-filled/50/000000/collage.png',
            'send_back': 'https://img.icons8.com/ios-filled/50/000000/layers.png',
            'bring_forward': 'https://img.icons8.com/ios-filled/50/000000/sort-up.png',
            'send_backward': 'https://img.icons8.com/ios-filled/50/000000/sort-down.png',
        }
        icons: dict = {}
        for key, url in urls.items():
            try:
                with urllib.request.urlopen(url) as resp:
                    data = resp.read()
                pm = QPixmap()
                pm.loadFromData(data)
                if not pm.isNull():
                    icons[key] = QIcon(pm)
            except Exception:
                # Fallback silently without icon
                pass
        return icons

    # ----- Text tool helpers -----
    def _place_text_item(self, scene_pos: QPointF) -> None:
        from PyQt5.QtWidgets import QGraphicsTextItem
        text_item = QGraphicsTextItem("Text")
        text_item.setDefaultTextColor(self.text_color)
        if self.text_font is not None:
            text_item.setFont(self.text_font)
        text_item.setTextInteractionFlags(Qt.TextEditorInteraction)
        text_item.setPos(scene_pos)
        text_item.setFlag(text_item.ItemIsMovable, True)
        text_item.setFlag(text_item.ItemIsSelectable, True)
        text_item.setZValue(self._Z_TEXT)
        self.scene.addItem(text_item)
        # Focus to start typing immediately
        text_item.setFocus()
        self._snapshot_scene()

    # ----- Insert image -----
    def _insert_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Insert Image", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if not path:
            return
        pm = QPixmap(path)
        if pm.isNull():
            QMessageBox.warning(self, "Load Failed", "Could not load the selected image.")
            return
        self._insert_pixmap(pm)

    def _insert_pixmap(self, pm: QPixmap) -> None:
        item = self.scene.addPixmap(pm)
        item.setFlag(item.ItemIsMovable, True)
        item.setFlag(item.ItemIsSelectable, True)
        item.setFlag(item.ItemIsFocusable, True)
        # Place at view center over canvas
        target_rect = self._base_pixmap_item.sceneBoundingRect()
        center = target_rect.center()
        item.setPos(center - QPointF(pm.width() / 2, pm.height() / 2))
        # Ensure on top by z-order but below text and drawing
        item.setZValue(self._Z_OVERLAY)
        self._snapshot_scene()

    # Insert captured snip into current editor as a new layer
    def insert_captured(self, pm: QPixmap) -> None:
        self._insert_pixmap(pm)

    def _paste_from_clipboard(self) -> None:
        cb = QApplication.clipboard()
        md = cb.mimeData()
        img = cb.image()
        if not img.isNull():
            self._insert_pixmap(QPixmap.fromImage(img))
            return
        if md and md.hasUrls():
            for url in md.urls():
                path = url.toLocalFile()
                if path:
                    pm = QPixmap(path)
                    if not pm.isNull():
                        self._insert_pixmap(pm)
                        return

    # ----- Crop -----
    def _apply_crop(self, scene_rect: QRectF) -> None:
        if scene_rect.width() < 5 or scene_rect.height() < 5:
            return
        # Intersect with current export area to avoid empty crops
        scene_rect = scene_rect.intersected(self._target_rect())
        if scene_rect.isEmpty():
            return
        img = QImage(int(scene_rect.width()), int(scene_rect.height()), QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        painter = None
        try:
            from PyQt5.QtGui import QPainter
            painter = QPainter(img)
            painter.translate(-scene_rect.topLeft())
            self.scene.render(painter, target=QRectF(img.rect()), source=scene_rect)
        finally:
            if painter is not None:
                painter.end()
        self._reset_scene_with_pixmap(QPixmap.fromImage(img))
        # Exit crop mode
        self.crop_action.setChecked(False)
        self.current_tool = None
        self._snapshot_scene()


    def _reset_scene_with_pixmap(self, pixmap: QPixmap) -> None:
        self.scene.clear()
        self._base_pixmap_item = self.scene.addPixmap(pixmap)
        self._base_pixmap_item.setFlag(self._base_pixmap_item.ItemIsSelectable, False)
        self._base_pixmap_item.setFlag(self._base_pixmap_item.ItemIsMovable, False)
        self._base_pixmap_item.setZValue(self._Z_BASE)
        # Re-create outline safely
        self._canvas_outline = None
        self._update_canvas_outline()
        # Clear transform handles
        self._transform_handles = []
        # Ensure all items in the scene have proper flags
        self._restore_item_properties()
        # Update transform handles if in transform mode
        if self._transform_mode:
            self._update_transform_handles()

    def _restore_item_properties(self) -> None:
        """Restore proper flags and properties for all scene items after undo/redo"""
        for item in self.scene.items():
            if item is self._base_pixmap_item or item is self._canvas_outline:
                continue
            # Ensure images and text are selectable and movable
            item.setFlag(item.ItemIsSelectable, True)
            item.setFlag(item.ItemIsMovable, True)
            # Set proper Z-order based on item type
            if hasattr(item, 'pixmap'):  # Image item
                item.setZValue(self._Z_OVERLAY)
            elif hasattr(item, 'setDefaultTextColor'):  # Text item
                item.setZValue(self._Z_TEXT)
            elif hasattr(item, 'path'):  # Drawing path
                item.setZValue(self._Z_DRAWING)

    # ----- Settings handlers -----
    def _choose_pen_color(self) -> None:
        color = QColorDialog.getColor(self.pen_color, self, "Choose Pen Color")
        if color.isValid():
            self.pen_color = color

    def _choose_pen_width(self) -> None:
        val, ok = QInputDialog.getInt(self, "Pen Width", "Width (px):", self.pen_width, 1, 100, 1)
        if ok:
            self.pen_width = val

    def _choose_text_color(self) -> None:
        color = QColorDialog.getColor(self.text_color, self, "Choose Text Color")
        if color.isValid():
            self.text_color = color
            # Apply to selected text items
            for item in self._selected_items():
                if hasattr(item, 'setDefaultTextColor'):
                    item.setDefaultTextColor(color)

    def _choose_text_font(self) -> None:
        font, ok = QFontDialog.getFont(self.text_font if self.text_font else QFont(), self, "Choose Text Font")
        if ok:
            self.text_font = font
            # Apply to selected text items
            for item in self._selected_items():
                if hasattr(item, 'setFont'):
                    item.setFont(font)

    # ----- Undo / Redo -----
    def _snapshot_scene(self, clear_forward: bool = True) -> None:
        img = self._render_to_image()
        if clear_forward and self._history_index < len(self._history) - 1:
            self._history = self._history[: self._history_index + 1]
        self._history.append(img)
        self._history_index = len(self._history) - 1

    def _undo(self) -> None:
        if self._history_index <= 0:
            return
        self._history_index -= 1
        img = self._history[self._history_index]
        self._reset_scene_with_pixmap(QPixmap.fromImage(img))

    def _redo(self) -> None:
        if self._history_index >= len(self._history) - 1:
            return
        self._history_index += 1
        img = self._history[self._history_index]
        self._reset_scene_with_pixmap(QPixmap.fromImage(img))

    # ----- Canvas outline -----
    def _update_canvas_outline(self) -> None:
        rect = self._base_pixmap_item.sceneBoundingRect()
        from PyQt5.QtWidgets import QGraphicsRectItem
        if self._canvas_outline is not None:
            try:
                if self._canvas_outline.scene() == self.scene:
                    self.scene.removeItem(self._canvas_outline)
            except (RuntimeError, AttributeError):
                pass
            self._canvas_outline = None
        outline = QGraphicsRectItem(rect)
        # High-contrast dashed border so it stands out
        pen = QPen(QColor(0, 200, 255), 2, Qt.DashLine)
        pen.setCosmetic(True)
        outline.setPen(pen)
        outline.setZValue(self._Z_OUTLINE)  # keep visible over content
        outline.setFlag(outline.ItemIsSelectable, False)
        outline.setFlag(outline.ItemIsMovable, False)
        self.scene.addItem(outline)
        self._canvas_outline = outline

    # ----- Transform handles for selected images -----
    def _update_transform_handles(self) -> None:
        # Remove old handles safely
        if hasattr(self, '_transform_handles'):
            try:
                for h in self._transform_handles:
                    if h.scene() == self.scene:
                        self.scene.removeItem(h)
            except Exception:
                pass
            # Clear the handles list
            self._transform_handles = []
        
        if not self._transform_mode:
            return
            
        # Show handles around selected items only
        selected_items = self._selected_items()
        if not selected_items:
            return
            
        # Create handles for each selected item
        self._transform_handles = []
        for item in selected_items:
            self._create_handles_for_item(item)
    
    def _create_handles_for_item(self, item) -> None:
        from PyQt5.QtWidgets import QGraphicsRectItem
        rect = item.sceneBoundingRect()
        
        # Create 8 handles around the item
        points = [
            rect.topLeft(),
            rect.topRight(), 
            rect.bottomLeft(),
            rect.bottomRight(),
            QPointF(rect.center().x(), rect.top()),
            QPointF(rect.center().x(), rect.bottom()),
            QPointF(rect.left(), rect.center().y()),
            QPointF(rect.right(), rect.center().y()),
        ]
        
        handles = []
        cursors = [Qt.SizeFDiagCursor, Qt.SizeBDiagCursor, Qt.SizeBDiagCursor, Qt.SizeFDiagCursor,
                   Qt.SizeVerCursor, Qt.SizeVerCursor, Qt.SizeHorCursor, Qt.SizeHorCursor]
        
        for i, (pos, cursor) in enumerate(zip(points, cursors)):
            handle = QGraphicsRectItem(pos.x() - 4, pos.y() - 4, 8, 8)
            handle.setBrush(QColor(0, 122, 204))
            handle.setPen(QPen(Qt.NoPen))
            handle.setZValue(self._Z_HANDLES)
            handle.setFlag(handle.ItemIsMovable, False)  # Don't make handles movable
            handle.setFlag(handle.ItemIsSelectable, False)
            handle.setCursor(cursor)
            self.scene.addItem(handle)
            handles.append(handle)
            
        # Store handles with the item for later reference
        if not hasattr(item, '_transform_handles'):
            item._transform_handles = handles
            
        # Connect handle mouse events - create a closure to capture the item and handles
        for i, handle in enumerate(handles):
            handle.mousePressEvent = self._make_transform_handle_press(item, i, handles)
            handle.mouseMoveEvent = self._make_transform_handle_move(item, i, handles)
            handle.mouseReleaseEvent = self._make_transform_handle_release(item, i, handles)
            
        self._transform_handles.extend(handles)
    
    def _make_transform_handle_press(self, target_item, handle_idx, handles):
        def _on_press(event):
            # Store initial position and item bounds for drag calculations
            self._transform_start_pos = event.scenePos()
            self._transform_target_item = target_item
            self._transform_handle_idx = handle_idx
            self._transform_original_bounds = target_item.sceneBoundingRect()
            event.accept()
        return _on_press
    
    def _make_transform_handle_move(self, target_item, handle_idx, handles):
        def _on_move(event):
            if not hasattr(self, '_transform_start_pos') or self._transform_target_item != target_item:
                return
            
            # Get current mouse position
            current_pos = event.scenePos()
            start_pos = self._transform_start_pos
            original_rect = self._transform_original_bounds
            
            # Start with original bounds
            x1, y1 = original_rect.left(), original_rect.top()
            x2, y2 = original_rect.right(), original_rect.bottom()
            
            # Calculate how much the handle has moved
            dx = current_pos.x() - start_pos.x()
            dy = current_pos.y() - start_pos.y()
            
            # Apply the movement to the appropriate edges based on handle
            if handle_idx == 0:  # top-left
                x1 = original_rect.left() + dx
                y1 = original_rect.top() + dy
            elif handle_idx == 1:  # top-right
                x2 = original_rect.right() + dx
                y1 = original_rect.top() + dy
            elif handle_idx == 2:  # bottom-left
                x1 = original_rect.left() + dx
                y2 = original_rect.bottom() + dy
            elif handle_idx == 3:  # bottom-right
                x2 = original_rect.right() + dx
                y2 = original_rect.bottom() + dy
            elif handle_idx == 4:  # top-center
                y1 = original_rect.top() + dy
            elif handle_idx == 5:  # bottom-center
                y2 = original_rect.bottom() + dy
            elif handle_idx == 6:  # left-center
                x1 = original_rect.left() + dx
            elif handle_idx == 7:  # right-center
                x2 = original_rect.right() + dx
            
            # Ensure minimum size
            new_w = max(10, abs(x2 - x1))
            new_h = max(10, abs(y2 - y1))
            
            # Normalize coordinates
            if x2 < x1:
                x1, x2 = x2, x1
            if y2 < y1:
                y1, y2 = y2, y1
            
            # Transform the item
            if hasattr(target_item, 'pixmap'):  # Pixmap item
                original_pm = target_item.pixmap()
                scaled_pm = original_pm.scaled(int(new_w), int(new_h), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                target_item.setPixmap(scaled_pm)
                target_item.setPos(x1, y1)
            else:  # Other items like text
                # Scale the item's transform
                scale_x = new_w / original_rect.width()
                scale_y = new_h / original_rect.height()
                transform = QTransform()
                transform.translate(x1, y1)
                transform.scale(scale_x, scale_y)
                target_item.setTransform(transform)
            
            # Update handle positions
            self._position_handles_for_item(target_item, handles)
            
            event.accept()
        return _on_move
    
    def _make_transform_handle_release(self, target_item, handle_idx, handles):
        def _on_release(event):
            # Clean up transform state
            if hasattr(self, '_transform_start_pos'):
                delattr(self, '_transform_start_pos')
            if hasattr(self, '_transform_target_item'):
                delattr(self, '_transform_target_item')
            if hasattr(self, '_transform_handle_idx'):
                delattr(self, '_transform_handle_idx')
            if hasattr(self, '_transform_original_bounds'):
                delattr(self, '_transform_original_bounds')
            
            # Update handle positions after transformation
            self._update_transform_handles()
            # Clear any stored handles on the target item
            if hasattr(target_item, '_transform_handles'):
                delattr(target_item, '_transform_handles')
            self._snapshot_scene()
            event.accept()
        return _on_release
    
    def _position_handles_for_item(self, item, handles):
        """Position handles around a specific item"""
        rect = item.sceneBoundingRect()
        points = [
            rect.topLeft(),
            rect.topRight(), 
            rect.bottomLeft(),
            rect.bottomRight(),
            QPointF(rect.center().x(), rect.top()),
            QPointF(rect.center().x(), rect.bottom()),
            QPointF(rect.left(), rect.center().y()),
            QPointF(rect.right(), rect.center().y()),
        ]
        for p, h in zip(points, handles):
            h.setRect(p.x() - 4, p.y() - 4, 8, 8)

    # ----- Scene sync / transform mode -----
    def _on_scene_changed(self, *_args):
        self._update_canvas_outline()
        if self._transform_mode:
            self._update_transform_handles()

    def _on_selection_changed(self) -> None:
        """Called when scene selection changes - update transform handles if in transform mode"""
        if self._transform_mode:
            self._update_transform_handles()

    def _toggle_transform_mode(self, checked: bool) -> None:
        self._transform_mode = bool(checked)
        if checked:
            # Clear other tools
            self.draw_action.setChecked(False)
            self.text_action.setChecked(False)
            self.crop_action.setChecked(False)
            self.current_tool = 'transform'
        else:
            self.current_tool = None
        self._update_transform_handles()

    # ----- Z-order helpers -----
    def _selected_items(self):
        return [i for i in self.scene.selectedItems() if i is not self._base_pixmap_item and i is not self._canvas_outline]

    def _max_z_value(self) -> float:
        max_z = 0.0
        for i in self.scene.items():
            if i is self._canvas_outline:
                continue
            max_z = max(max_z, i.zValue())
        return max_z

    def _min_z_value(self) -> float:
        min_z = 0.0
        for i in self.scene.items():
            if i is self._canvas_outline:
                continue
            min_z = min(min_z, i.zValue())
        return min_z

    def _bring_to_front(self) -> None:
        z = self._max_z_value() + 1
        for i in self._selected_items():
            i.setZValue(z)
            z += 1

    def _send_to_back(self) -> None:
        z = self._min_z_value() - 1
        for i in self._selected_items():
            i.setZValue(z)
            z -= 1

    def _bring_forward(self) -> None:
        for i in self._selected_items():
            i.setZValue(i.zValue() + 1)

    def _send_backward(self) -> None:
        for i in self._selected_items():
            i.setZValue(i.zValue() - 1)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    pm = QPixmap(800, 500)
    pm.fill(Qt.white)
    win = EditorWindow(pm)
    win.show()
    sys.exit(app.exec_())


