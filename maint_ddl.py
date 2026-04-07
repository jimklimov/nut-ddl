#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Script to maintain the NUT DDL knowledge base, inspired by
# nut-website::tools/nut-ddl.py
#
#   Copyright (C) 2014 - Daniele Pezzini <hyouko@gmail.com>
#   Copyright (C) 2022 - 2026 - Jim Klimov <jimklimov+nut@gmail.com>
#
#   This program is free software; you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation; either version 2 of the License, or
#   (at your option) any later version.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with this program; if not, write to the Free Software
#   Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA 02111-1307 USA

import re
import os
import pathlib
import argparse

class DDLStructuredFilename:
    """
    See README
    See also getInfoFFN() in nut-ddl.py
    """

    def __init__(
        manufacturer: str,
        model: str,
        drvname: str,
        nut_version: str,
        report_number: [str | int],
        file_type: str,
        subdir: str|None = None
    ):
        if not validateSubstring(manufacturer):
            raise ValueError("manufacturer contains unsupported characters")
        if not validateSubstring(model):
            raise ValueError("model contains unsupported characters")
        if not validateSubstring(drvname):
            raise ValueError("drvname contains unsupported characters")
        if not validateSubstring(nut_version):
            raise ValueError("nut_version contains unsupported characters")

        self.manufacturer = manufacturer
        self.model = model
        self.drvname = drvname
        self.nut_version = nut_version

        if type(report_number) is str:
            _trimmed = report_number.lstrip('0')
            if _trimmed == "":
                _trimmed = "0"
            self.report_number = int(_trimmed)
        else:
            self.report_number = report_number

        if self.report_number < 1:
            raise ValueError("report_number '%s' is out of range" % report_number)

        _trimmed = file_type.lower().lstrip('.')
        if _trimmed in ["dev", "nds", "seq"]:
            self.file_type = _trimmed
        else:
            raise ValueError("file_type '%s' is not supported (expected: 'dev', 'seq' or 'nds')" % file_type)

        if subdir is not None and not validateSubstring(subdir):
            raise ValueError("subdir containes unsupported characters")
        self.subdir = subdir

    def str(self):
        return "%s__%s__%s__%s__%02u.%s" % (
            self.manufacturer.replace(" ", "_"),
            self.model.replace(" ", "_"),
            self.drvname,
            self.nut_version,
            self.report_number,
            self.file_type
            )

    def __lt__(self, other):
        """
        Return True if "self" goes before "other" in sorting.
        Raise an exception for things that claim to be equal but are not.

        From README:

        * +<report-number>+ is the progressive number of reports available for a
          device limited to a version of NUT (also if the driver, +<driver-name>+,
          is different from one report to another), i.e. for each device:

        ** every report being the first one for a particular version of NUT must
           have a report number equal to +01+.

        ** every report still in the same version number must increase the report
           number also if the driver is not the same as the other ones

        * +.seq+ files generated from a specific +.dev+ file must have the same
          name of the +.dev+ file, e.g.:
            Dell__UPS_Tower_1920W_HV__snmp-ups__2.6.0__01.dev
            Dell__UPS_Tower_1920W_HV__snmp-ups__2.6.0__01.seq
        """
        # First check for variants of same device per NUT version:
        if self.manufacturer == other.manufacturer and \
                self.model == other.model:

            if self.nut_version == other.nut_version:
                # Is it bogus?
                if self.report_number == other.report_number:
                    if self.drvname != other.drvname:
                        raise ValueError("Comparing two reports that claim to be same but are not (drvname): '%s' vs '%s'" % (str(self), str(other)))

                    if self.file_type == "dev" and other.file_type == "seq":
                        return True
                    if self.file_type == "seq" and other.file_type == "dev":
                        return False

                    if self.file_type != other.file_type:
                        raise ValueError("Comparing two reports that claim to be same but are not (file_type): '%s' vs '%s'" % (str(self), str(other)))

                    # equal => not less-than
                    return False

                return (self.report_number < other.report_number)
            else:
                return (self.nut_version < other.nut_version)

        # Not same mfr+model(+nutver) below:
        if self.manufacturer != other.manufacturer:
            return (self.manufacturer < other.manufacturer)

        if self.model != other.model:
            return (self.model <= other.model)

        if self.drvname != other.drvname:
            return (self.drvname < other.drvname)


    @staticmethod
    def validateSubstring(s: str, isFFN: bool = False):
        """ Follow README chapter "A message to you, Rudy" """
        if s is None or s.trim() == "" \
                or '@' in s or '$' in s or '"' in s or ':' in s \
                or '(' in s or ')' in s or '[' in s or ']' in s \
                or '{' in s or '}' in s or '<' in s or '>':
            return False

        if not isFFN:
            if '.' in s:
                return False

        return True

    @staticmethod
    def fromFFN(inputFile: str):
        # [/path/to/]<manufacturer>__<model>__<driver_name>__<NUT_version>__<report_number>.{dev,nds}
        [ filePath, fileNameExt ] = os.path.split(inputFile)
        [ fileName, fileExt ] = os.path.splitext(fileNameExt)
        fileType = fileExt[1:]

        # <manufacturer>__<model>__<driver_name>__<NUT_version>__<report_number>
        infos = fileName.split("__")
        if len(infos) < 5:
            raise ValueError("File name '%s' should contain exactly 5 elements separated by '__':\t<manufacturer>__<model>__<driver_name>__<NUT_version>__<report_number>.{dev,nds}" % fileName)

        manufacturer = infos[0].replace("_", " ")
        model = infos[1].replace("_", " ")
        driverName = infos[2]
        nutVersion = infos[3]
        reportNumber = infos[4]

        return DDLStructuredFilename(manufacturer, model, driverName, nutVersion, reportNumber, fileType, filePath)
