def rewriteZipAsWebPOnDisk(self, compression_level=ZIP_STORED) -> Path:
        """
        Convert every page to WEBP in a new zip at the original filepath.
        The previous archive is moved to ../out relative to the current archive directory.
        """
        if self.isRAR:
            raise ValueError("RAR sources are not supported for in-place WEBP zip rewrite")

        self.calcDirectoryList()
        max_digits = len(str(self.pageCount))

        webp_entries:List[Tuple[str, bytes]] = []
        for idx, rel_name in enumerate(self.directoryList):
            src_ext = getFileExtension(rel_name)
            src_bytes = self.loadPageBytes(idx)
            webp_bytes = ComicFile.convertImageBytes(src_bytes, src_ext, File_Formats.WEBP, quality=100)
            out_name = f"{str(idx + 1).zfill(max_digits)}.{File_Formats.WEBP}"
            webp_entries.append((out_name, webp_bytes))

        self.closeZip()

        old_path = self.filepath
        out_dir = old_path.parent.parent.joinpath("out")
        out_dir.mkdir(parents=True, exist_ok=True)

        backup_path = out_dir.joinpath(old_path.name)
        if backup_path.exists():
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = out_dir.joinpath(f"{old_path.stem}_{stamp}{old_path.suffix}")

        old_path.rename(backup_path)

        with ZipFile(old_path, "w", compresslevel=compression_level) as out_zip:
            for rel_name, data in webp_entries:
                out_zip.writestr(rel_name, data)

        self.calcDirectoryList(force=True)
        return old_path