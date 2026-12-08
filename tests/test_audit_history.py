import unittest
from taxora.audit_history import AuditLog, AuditError

class AuditHistoryTests(unittest.TestCase):
    def test_append_records_actor_action_and_chain(self):
        log=AuditLog()
        e1=log.append("alice","update","line 5 changed 0.00 -> 10.00")
        e2=log.append("bob","approve","return rev 3")
        self.assertEqual(len(log.entries),2)
        self.assertEqual(e2.previous_hash,e1.entry_hash)
        self.assertEqual(log.verify(),True)

    def test_tampering_is_detected(self):
        log=AuditLog()
        log.append("alice","update","line 5 changed")
        log.entries[0]=type(log.entries[0])(**{**log.entries[0].__dict__,"detail":"line 5 changed silently"})
        self.assertFalse(log.verify())

    def test_empty_actor_or_action_refused(self):
        log=AuditLog()
        with self.assertRaises(AuditError):
            log.append("","update","x")
        with self.assertRaises(AuditError):
            log.append("alice","","x")

    def test_entries_cannot_be_removed_without_detection(self):
        log=AuditLog()
        log.append("alice","update","a")
        log.append("alice","update","b")
        del log.entries[0]
        self.assertFalse(log.verify())

    def test_records_round_trip_and_reject_tampering(self):
        log=AuditLog()
        log.append("alice", "update", "line 5 changed")
        log.append("bob", "approve", "return rev 3")
        restored=AuditLog.from_records(log.records())
        self.assertEqual(restored.records(), log.records())
        altered=log.records(); altered[1]["detail"]="silently changed"
        with self.assertRaises(AuditError):
            AuditLog.from_records(altered)

    def test_invalid_serialized_audit_shape_is_refused(self):
        with self.assertRaises(AuditError):
            AuditLog.from_records({})

if __name__=="__main__":
    unittest.main()
