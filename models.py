#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database models using SQLAlchemy ORM
Defines the database schema for the Hunyuan3D application
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Index, func

# Initialize SQLAlchemy
db = SQLAlchemy()


class JobStatus(db.Model):
    """Job status tracking model"""
    __tablename__ = 'job_status'
    
    session_id = db.Column(db.String(32), primary_key=True, nullable=False)
    status = db.Column(db.String(50), nullable=False, default='starting')
    progress = db.Column(db.Integer, default=0)
    message = db.Column(db.Text)
    result_path = db.Column(db.String(500))
    error = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Indexes for better performance
    __table_args__ = (
        Index('idx_job_status_session_id', 'session_id'),
        Index('idx_job_status_status', 'status'),
        Index('idx_job_status_created_at', 'created_at'),
    )
    
    def __repr__(self):
        return f'<JobStatus {self.session_id}: {self.status}>'
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'session_id': self.session_id,
            'status': self.status,
            'progress': self.progress,
            'message': self.message,
            'result_path': self.result_path,
            'error': self.error,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class History(db.Model):
    """History tracking model"""
    __tablename__ = 'history'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    session_id = db.Column(db.String(32), nullable=False)  # 移除外键约束
    filename = db.Column(db.String(255), nullable=False)
    upload_time = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(50), nullable=False)
    style = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Indexes for better performance
    __table_args__ = (
        Index('idx_history_session_id', 'session_id'),
        Index('idx_history_created_at', 'created_at'),
        Index('idx_history_status', 'status'),
    )
    
    def __repr__(self):
        return f'<History {self.session_id}: {self.filename}>'
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'filename': self.filename,
            'upload_time': self.upload_time,
            'status': self.status,
            'style': self.style,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class DatabaseManager:
    """Database manager using SQLAlchemy ORM"""
    
    def __init__(self, app=None):
        """Initialize database manager"""
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize with Flask app"""
        db.init_app(app)
        
        # Create tables
        with app.app_context():
            try:
                db.create_all()
                print("✅ Database tables created successfully")
            except Exception as e:
                print(f"❌ Error creating database tables: {e}")
                raise
    
    def create_job_status(self, session_id: str, status: str = "starting", 
                         progress: int = 0, message: str = "", 
                         result_path: str = None, error: str = None) -> bool:
        """Create a new job status record"""
        try:
            job_status = JobStatus(
                session_id=session_id,
                status=status,
                progress=progress,
                message=message,
                result_path=result_path,
                error=error
            )
            db.session.add(job_status)
            db.session.commit()
            return True
        except Exception as e:
            print(f"Error creating job status: {e}")
            db.session.rollback()
            return False
    
    def update_job_status(self, session_id: str, **kwargs) -> bool:
        """Update job status with provided fields"""
        try:
            job_status = JobStatus.query.filter_by(session_id=session_id).first()
            if not job_status:
                return False
            
            # Update fields
            for key, value in kwargs.items():
                if hasattr(job_status, key):
                    setattr(job_status, key, value)
            
            job_status.updated_at = datetime.utcnow()
            db.session.commit()
            return True
        except Exception as e:
            print(f"Error updating job status: {e}")
            db.session.rollback()
            return False
    
    def get_job_status(self, session_id: str) -> dict:
        """Get job status by session ID"""
        try:
            job_status = JobStatus.query.filter_by(session_id=session_id).first()
            if job_status:
                return job_status.to_dict()
            return None
        except Exception as e:
            print(f"Error getting job status: {e}")
            return None
    
    def delete_job_status(self, session_id: str) -> bool:
        """Delete job status record"""
        try:
            job_status = JobStatus.query.filter_by(session_id=session_id).first()
            if job_status:
                db.session.delete(job_status)
                db.session.commit()
                return True
            return False
        except Exception as e:
            print(f"Error deleting job status: {e}")
            db.session.rollback()
            return False
    
    def add_history_item(self, session_id: str, filename: str, 
                        upload_time: str, status: str, style: str) -> bool:
        """Add a new history item"""
        try:
            history_item = History(
                session_id=session_id,
                filename=filename,
                upload_time=upload_time,
                status=status,
                style=style
            )
            db.session.add(history_item)
            db.session.commit()
            return True
        except Exception as e:
            print(f"Error adding history item: {e}")
            db.session.rollback()
            return False
    
    def update_history_status(self, session_id: str, status: str) -> bool:
        """Update history item status"""
        try:
            history_item = History.query.filter_by(session_id=session_id).first()
            if history_item:
                history_item.status = status
                db.session.commit()
                return True
            return False
        except Exception as e:
            print(f"Error updating history status: {e}")
            db.session.rollback()
            return False
    
    def get_history_list(self, limit: int = 100) -> list:
        """Get history list ordered by creation time (newest first)"""
        try:
            history_items = History.query.order_by(History.created_at.desc()).limit(limit).all()
            return [item.to_dict() for item in history_items]
        except Exception as e:
            print(f"Error getting history list: {e}")
            return []
    
    def get_history_by_session_id(self, session_id: str) -> dict:
        """Get history item by session ID"""
        try:
            history_item = History.query.filter_by(session_id=session_id).first()
            if history_item:
                return history_item.to_dict()
            return None
        except Exception as e:
            print(f"Error getting history by session ID: {e}")
            return None
    
    def delete_history_item(self, session_id: str) -> bool:
        """Delete history item"""
        try:
            history_item = History.query.filter_by(session_id=session_id).first()
            if history_item:
                db.session.delete(history_item)
                db.session.commit()
                return True
            return False
        except Exception as e:
            print(f"Error deleting history item: {e}")
            db.session.rollback()
            return False
    
    def cleanup_old_records(self, days: int = 30) -> int:
        """Clean up old records older than specified days"""
        try:
            cutoff_date = datetime.utcnow() - db.func.interval(days, 'day')
            
            # Delete old job status records
            deleted_jobs = JobStatus.query.filter(JobStatus.created_at < cutoff_date).delete()
            
            # Delete old history records
            deleted_history = History.query.filter(History.created_at < cutoff_date).delete()
            
            db.session.commit()
            return deleted_jobs + deleted_history
        except Exception as e:
            print(f"Error cleaning up old records: {e}")
            db.session.rollback()
            return 0
    
    def get_database_stats(self) -> dict:
        """Get database statistics"""
        try:
            total_jobs = JobStatus.query.count()
            total_history = History.query.count()
            completed_jobs = JobStatus.query.filter_by(status='completed').count()
            error_jobs = JobStatus.query.filter_by(status='error').count()
            
            return {
                'total_jobs': total_jobs,
                'total_history': total_history,
                'completed_jobs': completed_jobs,
                'error_jobs': error_jobs
            }
        except Exception as e:
            print(f"Error getting database stats: {e}")
            return {}
    
    def cleanup_orphaned_history(self):
        """Clean up orphaned history records (without corresponding job_status)"""
        try:
            with self.app.app_context():
                # Find history records with session_ids that don't exist in job_status
                from sqlalchemy import text
                result = db.session.execute(text("""
                    DELETE h FROM history h 
                    LEFT JOIN job_status j ON h.session_id = j.session_id 
                    WHERE j.session_id IS NULL
                """))
                db.session.commit()
                return result.rowcount
        except Exception as e:
            print(f"Error cleaning up orphaned history: {e}")
            return 0


# Global database manager instance
db_manager = DatabaseManager()
